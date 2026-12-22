package id.deepfocus.feedlab

import android.Manifest
import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.view.Gravity
import android.view.MotionEvent
import android.view.accessibility.AccessibilityEvent
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import kotlin.math.abs

/**
 * Controlled emulator testing fixture for DeepFocus.
 * Simulates short-form video vertical swipes (Shorts), negative controls (Marketplace & Autoplay),
 * WhatsApp-style messages (Urgent, Casual/Defer, Priority Contact), and E-Commerce Promo notifications.
 */
class LabActivity : Activity() {
    private var page = 0
    private lateinit var header: TextView
    private lateinit var card: SwipeCard
    private lateinit var manager: NotificationManager

    private inner class SwipeCard : TextView(this@LabActivity) {
        private var startY = 0f

        init {
            isClickable = true
            gravity = Gravity.CENTER
            setTextColor(Color.WHITE)
            textSize = 24f
            render()
        }

        fun render() {
            text = "FeedLab / Video #${page + 1}\n\nGeser ke atas untuk video berikutnya"
            setBackgroundColor(if (page % 2 == 0) 0xFF094B50.toInt() else 0xFF164270.toInt())
        }

        override fun onTouchEvent(event: MotionEvent): Boolean {
            if (event.action == MotionEvent.ACTION_DOWN) {
                startY = event.y
            }
            if (event.action == MotionEvent.ACTION_UP && abs(startY - event.y) > 90f) {
                val delta = if (startY > event.y) 1 else -1
                if (page + delta < 0 || page + delta >= 50) return true
                page += delta
                render()
                @Suppress("DEPRECATION")
                val ev = AccessibilityEvent.obtain(AccessibilityEvent.TYPE_VIEW_SCROLLED).apply {
                    fromIndex = page
                    toIndex = page
                    itemCount = 50
                    scrollY = page * height
                    scrollDeltaY = delta * height
                    maxScrollY = 49 * height
                    isScrollable = true
                }
                sendAccessibilityEventUnchecked(ev)
            }
            return true
        }
    }

    private fun postNotification(id: Int, title: String, text: String, category: String) {
        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 101)
            return
        }
        val n = Notification.Builder(this, "lab")
            .setContentTitle(title)
            .setContentText(text)
            .setCategory(category)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .build()
        manager.notify(id, n)
    }

    private fun addRowButton(parent: LinearLayout, title: String, onClick: () -> Unit) {
        val btn = Button(this).apply {
            text = title
            isAllCaps = false
            setOnClickListener { onClick() }
        }
        parent.addView(btn, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        manager = getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(
            NotificationChannel("lab", "Uji DeepFocus", NotificationManager.IMPORTANCE_DEFAULT)
        )

        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 101)
        }

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            fitsSystemWindows = true
        }

        header = TextView(this).apply {
            text = "Shorts"
            textSize = 22f
            gravity = Gravity.CENTER
            isSelected = true
            isAccessibilityHeading = true
            setPadding(0, 16, 0, 16)
        }
        root.addView(header, LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)

        card = SwipeCard()
        root.addView(card, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f))

        val feedRow = LinearLayout(this)
        root.addView(feedRow)
        addRowButton(feedRow, "Shorts / Marketplace") {
            header.text = if (header.text == "Shorts") "Marketplace" else "Shorts"
        }
        addRowButton(feedRow, "Simulasi Autoplay") {
            page++
            card.render()
            card.sendAccessibilityEvent(AccessibilityEvent.TYPE_VIEW_SELECTED)
        }

        val waRow1 = LinearLayout(this)
        root.addView(waRow1)
        addRowButton(waRow1, "WA Darurat") {
            postNotification(
                110,
                "Ketua Kelas",
                "Sidang dimajukan, penguji udah di ruangan sekarang!",
                Notification.CATEGORY_MESSAGE
            )
        }
        addRowButton(waRow1, "WA Santai (Tunda)") {
            postNotification(
                111,
                "Grup Nongkrong (3 pesan)",
                "Budi: Liat kucing oren ini deh ngakak bgt",
                Notification.CATEGORY_MESSAGE
            )
        }

        val waRow2 = LinearLayout(this)
        root.addView(waRow2)
        addRowButton(waRow2, "WA Prioritas (Ibu)") {
            postNotification(
                112,
                "Ibu",
                "Nanti malam mau makan apa nak?",
                Notification.CATEGORY_MESSAGE
            )
        }
        addRowButton(waRow2, "Promo E-Comm") {
            postNotification(
                120,
                "Promo",
                "Flash sale diskon 90% voucher cashback gratis ongkir beli",
                Notification.CATEGORY_PROMO
            )
        }

        setContentView(root)
    }
}
