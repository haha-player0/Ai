package id.deepfocus.mobile.service

import android.accessibilityservice.AccessibilityService
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Rect
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import id.deepfocus.mobile.MainActivity
import id.deepfocus.mobile.domain.FocusStore
import id.deepfocus.mobile.ml.ModelRegistry
import id.deepfocus.mobile.ml.PageClassifier
import id.deepfocus.mobile.ml.TextEncoder
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 * AccessibilityService that monitors:
 * 1. Conservative short-form video transitions on YouTube Shorts, Instagram Reels,
 *    Facebook Reels, TikTok For You, and FeedLab (carrying over streak across direct
 *    short-feed switches; displaying Warn at move 4 and 120s Restrict at move 6).
 * 2. Optional mobile browser page relevance reminders (when browser_watch is enabled)
 *    using the on-device 6-class PageClassifier.
 */
@Suppress("DEPRECATION")
class FeedWatchService : AccessibilityService() {

    private val handler = Handler(Looper.getMainLooper())
    private var wm: WindowManager? = null
    private var banner: View? = null
    private var noteView: TextView? = null
    private var detailView: TextView? = null

    private var currentPkg = ""
    private var lastScrollTime = 0L
    private var warningEnd = 0L
    private var sessionEndMarker = 0L
    private var previousIndex = -1
    private var travel = 0
    private var locked = false
    private var inFeed = false
    private var lastBrowserKey = ""

    private var budget = 0
    private var foundFeed = false
    private var excluded = false
    private var anchor = 0
    private var oldAnchor = 0
    private var lastSeen = 0L

    override fun onServiceConnected() {
        super.onServiceConnected()
        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        live = true
        handler.removeCallbacks(pulse)
        handler.post(pulse)
    }

    private fun clear() {
        hide()
        inFeed = false
        previousIndex = -1
        oldAnchor = 0
        travel = 0
        lastScrollTime = 0L
        lastSeen = 0L
        currentPkg = ""
    }

    override fun onInterrupt() {
        clear()
    }

    override fun onDestroy() {
        live = false
        handler.removeCallbacksAndMessages(null)
        clear()
        super.onDestroy()
    }

    override fun onUnbind(intent: Intent?): Boolean {
        live = false
        handler.removeCallbacksAndMessages(null)
        clear()
        return super.onUnbind(intent)
    }

    private fun isEnabledNow(): Boolean =
        FocusStore.isActivelyMonitoring(this) && FocusStore.prefs(this).getBoolean("watch", true)

    private fun isBrowserWatchEnabled(): Boolean =
        FocusStore.isActivelyMonitoring(this) && FocusStore.prefs(this).getBoolean("browser_watch", false)

    private fun isSupportedFeedApp(pkg: String): Boolean {
        val p = FocusStore.prefs(this)
        return when (pkg) {
            "com.google.android.youtube" -> p.getBoolean("youtube", true)
            "com.instagram.android" -> p.getBoolean("instagram", true)
            "com.facebook.katana" -> p.getBoolean("facebook", true)
            "com.zhiliaoapp.musically", "com.ss.android.ugc.trill" -> p.getBoolean("tiktok", true)
            else -> isTrustedFeedLab(this, pkg)
        }
    }

    private fun isSupportedBrowser(pkg: String): Boolean = pkg in BROWSER_PACKAGES

    private fun sampleAnchor(node: AccessibilityNodeInfo, key: String) {
        if (anchor != 0 || !ANCHOR_ID_REGEX.matches(key)) return
        val rect = Rect()
        node.getBoundsInScreen(rect)
        if (rect.centerY() > resources.displayMetrics.heightPixels * 0.92f) return
        val t = lower(node.text)
        if (t.isNotEmpty()) anchor = t.hashCode()
    }

    private fun scan(node: AccessibilityNodeInfo?, depth: Int) {
        if (node == null || depth > 15 || --budget < 0 || excluded || node.isPassword) return
        if (node.isVisibleToUser) {
            val key = lower(node.viewIdResourceName)
            sampleAnchor(node, key)
            if (isExcludedPanel(key) && !node.isClickable) {
                excluded = true
                return
            }
            val selected = node.isSelected || node.isChecked
            if (selected || node.isHeading) {
                val desc = lower(node.contentDescription).ifEmpty { lower(node.text) }
                if (FEED_LABEL_REGEX.matches(desc)) foundFeed = true
                if (EXCLUDED_LABEL_REGEX.matches(desc)) excluded = true
            }
            if (FEED_VIEW_ID_REGEX.matches(key)) foundFeed = true
        }
        val childCount = node.childCount
        var j = 0
        while (j < childCount && budget > 0 && !excluded) {
            val child = node.getChild(j)
            if (child != null) {
                scan(child, depth + 1)
                child.recycle()
            }
            j++
        }
    }

    private fun isFeedSurface(pkg: String): Boolean {
        excluded = false
        val root = rootInActiveWindow ?: return false
        return try {
            if (pkg != root.packageName?.toString()) return false
            anchor = 0
            foundFeed = false
            excluded = false
            budget = 140
            scan(root, 0)
            foundFeed && !excluded
        } finally {
            root.recycle()
        }
    }

    private fun leaveFeed(hardReset: Boolean) {
        if (hardReset) {
            if (currentPkg.isNotEmpty() || FocusStore.count(this, "run") != 0) {
                FocusStore.resetStreak(this)
            }
        } else {
            FocusStore.markTransientFeedExit(this)
        }
        clear()
    }

    private fun checkBrowserPage(pkg: String) {
        if (!isBrowserWatchEnabled()) return
        val root = rootInActiveWindow ?: return
        try {
            if (pkg != root.packageName?.toString()) return
            val urlBar = findUrlBarText(root, 0, 120) ?: return
            val (host, path) = PageClassifier.parseHostAndPath(urlBar)
            if (host.isEmpty() || host in TextEncoder.MIXED_SOCIAL_HOSTS) return
            val key = "$host$path"
            if (key == lastBrowserKey) return
            lastBrowserKey = key

            val result = ModelRegistry.page(this).classify(
                title = host,
                urlOrHost = urlBar,
                mode = FocusStore.mode(this)
            )
            if (result.shouldAlert) {
                FocusStore.inc(this, "pages")
                warningEnd = FocusStore.now() + 10_000L
                showOverlay(
                    block = false,
                    customTitle = "Masih sesuai tujuan fokus?",
                    customDetail = "Perkiraan kategori · ${result.label} (${(result.score * 100).toInt()}%). Halaman tetap bisa dilanjutkan."
                )
            }
        } finally {
            root.recycle()
        }
    }

    private fun findUrlBarText(node: AccessibilityNodeInfo?, depth: Int, maxNodes: Int): String? {
        if (node == null || depth > 12 || maxNodes <= 0) return null
        val id = lower(node.viewIdResourceName)
        if (URL_BAR_ID_REGEX.matches(id)) {
            val txt = node.text?.toString()?.trim()
            if (!txt.isNullOrEmpty() && "." in txt && " " !in txt) return txt
        }
        var remaining = maxNodes - 1
        for (i in 0 until node.childCount) {
            if (remaining <= 0) break
            val child = node.getChild(i) ?: continue
            val found = findUrlBarText(child, depth + 1, remaining)
            child.recycle()
            if (found != null) return found
            remaining -= 4
        }
        return null
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event == null) return
        try {
            handleEvent(event)
        } catch (_: RuntimeException) {
            clear()
            FocusStore.inc(this, "errors")
        }
    }

    private fun handleEvent(event: AccessibilityEvent) {
        val pkg = event.packageName?.toString() ?: return
        val type = event.eventType

        if (isSupportedBrowser(pkg) && isBrowserWatchEnabled()) {
            if (type == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED ||
                type == AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED
            ) {
                val now = FocusStore.now()
                if (now - lastSeen >= 500L) {
                    lastSeen = now
                    checkBrowserPage(pkg)
                }
            }
            return
        }

        if (!isEnabledNow()) {
            if (inFeed || banner != null) clear()
            return
        }

        if (!isSupportedFeedApp(pkg)) {
            if (type == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) {
                if (pkg == packageName && banner != null &&
                    event.className?.toString() != MainActivity::class.java.name
                ) {
                    return
                }
                // Use transient exit so switching YouTube Shorts -> Recents -> TikTok carries over streak
                leaveFeed(hardReset = false)
            }
            return
        }

        val now = FocusStore.now()
        val p = FocusStore.prefs(this)
        if (sessionEndMarker != p.getLong("end", 0L)) {
            clear()
            lastBrowserKey = ""
            sessionEndMarker = p.getLong("end", 0L)
        }
        if (pkg != currentPkg) {
            // Do NOT reset streak when switching directly between supported short-video apps
            clear()
            currentPkg = pkg
        }
        if (type == AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED && now - lastSeen < 300L) return
        lastSeen = now

        if (!isFeedSurface(pkg)) {
            if (excluded ||
                type == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED ||
                type == AccessibilityEvent.TYPE_VIEW_SCROLLED
            ) {
                // Entering Marketplace / Profile / Comments / non-feed view genuinely ends the streak
                leaveFeed(hardReset = excluded)
            } else if (inFeed && banner != null) {
                hide()
            }
            return
        }

        inFeed = true
        if (p.getLong("lock", 0L) > now) {
            showOverlay(block = true)
            return
        }
        if (locked) hide()

        if (type != AccessibilityEvent.TYPE_VIEW_SCROLLED) {
            if (anchor != 0 && (oldAnchor == 0 || now - lastScrollTime > 1400L)) {
                oldAnchor = anchor
            }
            return
        }

        val src = event.source ?: return
        val rect = Rect()
        val badSource: Boolean
        try {
            src.getBoundsInScreen(rect)
            badSource = isExcludedPanel(lower(src.viewIdResourceName)) ||
                src.isEditable ||
                !src.isVisibleToUser
        } finally {
            src.recycle()
        }

        val dm = resources.displayMetrics
        if (badSource || rect.height() < dm.heightPixels * 0.52f || rect.width() < dm.widthPixels * 0.62f) {
            return
        }

        val dy = event.scrollDeltaY
        val index = event.fromIndex
        if (dy == 0 || dy == Int.MIN_VALUE || abs(event.scrollDeltaX.toLong()) > abs(dy.toLong())) {
            return
        }
        if (now - lastScrollTime > 1400L) travel = 0
        lastScrollTime = now
        travel += max(-rect.height(), min(dy, rect.height()))

        val indexed = index >= 0 && index == event.toIndex && event.itemCount > 1
        if (indexed && previousIndex == index) {
            travel = 0
            return
        }
        val anchorChanged = oldAnchor != 0 && anchor != 0 && oldAnchor != anchor
        if (oldAnchor == 0) oldAnchor = anchor

        if ((!indexed && !anchorChanged) || abs(travel) < rect.height() * 0.45f) {
            if (indexed && previousIndex < 0) previousIndex = index
            return
        }

        oldAnchor = anchor
        previousIndex = index
        travel = 0

        val count = FocusStore.recordShortFeedMove(this, pkg)
        if (count == FocusStore.WARN_THRESHOLD) {
            warningEnd = now + 12_000L
            showOverlay(block = false)
        }
        if (count >= FocusStore.RESTRICT_THRESHOLD && p.getBoolean("restrict", true)) {
            showOverlay(block = true)
        }
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun roundedBg(color: Int, radiusDp: Int): GradientDrawable =
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(radiusDp).toFloat()
        }

    private fun showOverlay(
        block: Boolean,
        customTitle: String? = null,
        customDetail: String? = null
    ) {
        if (banner != null && locked == block && customTitle == null) return
        hide()
        locked = block
        val manager = wm ?: return

        val wrapper = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setBackgroundColor(if (block) 0xF5072F2B.toInt() else 0x00000000)
            setPadding(dp(20), dp(20), dp(20), dp(28))
        }

        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            background = roundedBg(0xFF0B3F39.toInt(), 24)
            setPadding(dp(22), dp(22), dp(22), dp(20))
        }

        val badge = TextView(this).apply {
            text = "◉ DeepFocus"
            textSize = 13f
            setTextColor(0xFFAEF5BF.toInt())
            typeface = Typeface.DEFAULT_BOLD
        }
        card.addView(badge)

        noteView = TextView(this).apply {
            text = customTitle ?: if (block) "Saatnya kembali fokus" else "Sudah 4 perpindahan video"
            textSize = 20f
            setTextColor(Color.WHITE)
            typeface = Typeface.DEFAULT_BOLD
            gravity = Gravity.CENTER
            setPadding(0, dp(8), 0, dp(6))
        }
        card.addView(noteView)

        detailView = TextView(this).apply {
            text = customDetail ?: if (block) {
                "Feed dijeda sementara. Aplikasi lain tetap bisa digunakan."
            } else {
                "Dua perpindahan lagi akan menjeda feed selama 2 menit."
            }
            textSize = 14f
            setTextColor(0xFFD6ECE5.toInt())
            gravity = Gravity.CENTER
            setPadding(0, 0, 0, dp(16))
        }
        card.addView(detailView)

        val homeBtn = Button(this).apply {
            isAllCaps = false
            text = "Kembali ke beranda"
            textSize = 15f
            setTextColor(0xFF073F3B.toInt())
            typeface = Typeface.DEFAULT_BOLD
            background = roundedBg(0xFFAEF5BF.toInt(), 14)
            setOnClickListener {
                leaveFeed(hardReset = true)
                performGlobalAction(GLOBAL_ACTION_HOME)
            }
        }
        card.addView(
            homeBtn,
            LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        )

        val secondaryBtn = Button(this).apply {
            isAllCaps = false
            text = if (block) "Batalkan jeda" else "Lanjut sekali"
            textSize = 14f
            setTextColor(Color.WHITE)
            background = roundedBg(0x33FFFFFF, 14)
            setOnClickListener {
                if (locked) {
                    FocusStore.clearLock(this@FeedWatchService, countAsOverride = true)
                }
                hide()
            }
        }
        val secLp = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply { topMargin = dp(10) }
        card.addView(secondaryBtn, secLp)

        wrapper.addView(
            card,
            LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        )

        val lp = WindowManager.LayoutParams(
            WindowManager.LayoutParams.MATCH_PARENT,
            if (block) WindowManager.LayoutParams.MATCH_PARENT else WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = if (block) Gravity.CENTER else Gravity.BOTTOM
        }

        manager.addView(wrapper, lp)
        banner = wrapper
    }

    private fun hide() {
        val view = banner
        if (view != null) {
            try {
                wm?.removeViewImmediate(view)
            } catch (_: IllegalArgumentException) {
            }
            banner = null
        }
        locked = false
    }

    private val pulse = object : Runnable {
        override fun run() {
            try {
                if (!isEnabledNow() && !isBrowserWatchEnabled()) {
                    if (inFeed || banner != null) clear()
                } else if (banner != null) {
                    val left = min(
                        FocusStore.remainingMillis(this@FeedWatchService),
                        FocusStore.prefs(this@FeedWatchService).getLong("lock", 0L) - FocusStore.now()
                    )
                    if ((locked && left <= 0L) || (!locked && FocusStore.now() >= warningEnd)) {
                        hide()
                    } else if (locked && !isFeedSurface(currentPkg)) {
                        hide()
                    } else if (locked) {
                        val secs = (left + 999L) / 1000L
                        detailView?.text = "Feed dijeda $secs detik lagi. Aplikasi lain tetap bisa digunakan."
                    }
                }
            } catch (_: RuntimeException) {
                hide()
            }
            handler.postDelayed(this, if (banner == null) 2000L else 500L)
        }
    }

    companion object {
        @Volatile
        var live: Boolean = false
            private set

        const val FEEDLAB_PKG = "id.deepfocus.feedlab"

        private val BROWSER_PACKAGES = setOf(
            "com.android.chrome",
            "com.microsoft.emmx",
            "com.brave.browser",
            "org.mozilla.firefox",
            "com.sec.android.app.sbrowser"
        )

        private val URL_BAR_ID_REGEX = Regex(
            """.*:id/(url_bar|location_bar_edit_text|mozac_browser_toolbar_url_view)$"""
        )

        private val PANEL_REGEX = Regex(
            """.*(comments?|komentar|live_chat|checkout|marketplace|shopping_cart|profile_grid|search_results|bottom_sheet|inbox_list).*"""
        )
        private val ANCHOR_ID_REGEX = Regex(
            """.*:id/(reel_channel_name|reel_title|clips_caption|video_caption|author_name|desc|video_desc)$"""
        )
        private val FEED_LABEL_REGEX = Regex("""(shorts|reels|for you|untuk anda|untukmu)(,.*)?""")
        private val EXCLUDED_LABEL_REGEX = Regex(
            """(shop|toko|profile|profil|marketplace|komentar|comments|following|mengikuti)(,.*)?"""
        )
        private val FEED_VIEW_ID_REGEX = Regex(
            """.*:id/(reel_watch_player|reel_player_page_container|reel_watch_sequence|shorts_player|clips_viewer_view_pager|clips_viewer_root|reels_viewer|reels_view_pager|for_you_feed).*"""
        )

        private fun lower(cs: CharSequence?): String = cs?.toString()?.lowercase(Locale.ROOT) ?: ""

        private fun isExcludedPanel(s: String): Boolean = PANEL_REGEX.matches(s)

        fun isTrustedFeedLab(context: Context, pkg: String): Boolean {
            if (pkg != FEEDLAB_PKG) return false
            return try {
                context.packageManager.checkSignatures(pkg, context.packageName) ==
                    PackageManager.SIGNATURE_MATCH
            } catch (_: Exception) {
                false
            }
        }
    }
}
