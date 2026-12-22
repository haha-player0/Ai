package id.deepfocus.mobile.domain

import java.util.Locale

/**
 * Pure JVM-testable helpers for short-form video feed surface recognition
 * across YouTube Shorts, Instagram Reels, Facebook Reels, TikTok, and FeedLab.
 */
object FeedSurfaceRules {
    private val FEED_LABEL_REGEX = Regex(
        """^(shorts|reels|for you|untuk anda|untukmu|fyp)(\b|,|\s).*|^(shorts|reels|for you|untuk anda|untukmu|fyp)$"""
    )
    private val EXCLUDED_LABEL_REGEX = Regex(
        """^(shop|toko|profile|profil|marketplace|komentar|comments|inbox|kotak masuk|friends|teman|search|cari|subscriptions|langganan|library|koleksi|you|anda)(\b|,).*|^(shop|toko|profile|profil|marketplace|komentar|comments|inbox|kotak masuk|search|cari)$"""
    )
    private val FEED_VIEW_ID_REGEX = Regex(
        """.*:id/(reel_watch_player|reel_player.*|reel_recycler.*|reel_watch_sequence|reel_watch_fragment.*|reel_progress_bar|reel_dyn.*|shorts_player.*|shorts_video.*|shorts_container.*|clips_viewer.*|clips_video.*|clips_swipe.*|reels_viewer.*|reels_view_pager|for_you_feed|feed_pager|vertical_view_pager).*"""
    )
    private val PANEL_REGEX = Regex(
        """.*(comments?|komentar|live_chat|checkout|marketplace|shopping_cart|profile_grid|search_results|bottom_sheet|inbox_list|watch_while_time_bar).*"""
    )
    private val SHORT_ACTION_REGEX = Regex(
        """\b(like|suka|dislike|tidak suka|comment|komentar|share|bagikan|remix|duet|stitch|original sound|suara asli|audio asli)\b"""
    )
    private val ANCHOR_ID_REGEX = Regex(
        """.*:id/(reel_channel_name|reel_title|clips_caption|video_caption|author_name|desc|video_desc|channel_name|title).*"""
    )
    private val NUMERIC_OR_TIME_REGEX = Regex("""^[\d.,:\skKmMbB+%/-]+$""")

    fun isFeedLabel(raw: String): Boolean {
        val s = raw.trim().lowercase(Locale.ROOT)
        return s.isNotEmpty() && FEED_LABEL_REGEX.matches(s)
    }

    fun isExcludedLabel(raw: String): Boolean {
        val s = raw.trim().lowercase(Locale.ROOT)
        return s.isNotEmpty() && EXCLUDED_LABEL_REGEX.matches(s)
    }

    fun isFeedViewId(id: String): Boolean =
        id.isNotEmpty() && FEED_VIEW_ID_REGEX.matches(id.lowercase(Locale.ROOT))

    fun isExcludedPanelId(id: String): Boolean =
        id.isNotEmpty() && PANEL_REGEX.matches(id.lowercase(Locale.ROOT))

    fun isShortVideoAction(raw: String): Boolean {
        val s = raw.trim().lowercase(Locale.ROOT)
        return s.length in 3..60 && SHORT_ACTION_REGEX.containsMatchIn(s)
    }

    fun isAnchorViewId(id: String): Boolean =
        id.isNotEmpty() && ANCHOR_ID_REGEX.matches(id.lowercase(Locale.ROOT))

    fun isUsefulAnchorText(raw: String): Boolean {
        val s = raw.trim()
        if (s.length !in 4..120) return false
        if (NUMERIC_OR_TIME_REGEX.matches(s)) return false
        val low = s.lowercase(Locale.ROOT)
        if (low in setOf("shorts", "reels", "for you", "untuk anda", "home", "beranda", "subscribe", "ikuti", "follow", "like", "suka", "share", "bagikan", "comment", "komentar")) {
            return false
        }
        return true
    }

    fun isTikTokPackage(pkg: String): Boolean =
        pkg == "com.zhiliaoapp.musically" ||
            pkg == "com.ss.android.ugc.trill" ||
            pkg == "com.zhiliaoapp.musically.go"

    fun appDisplayName(pkg: String): String = when (pkg) {
        "com.google.android.youtube" -> "YouTube"
        "com.instagram.android" -> "Instagram"
        "com.facebook.katana" -> "Facebook"
        "com.zhiliaoapp.musically", "com.ss.android.ugc.trill", "com.zhiliaoapp.musically.go" -> "TikTok"
        "id.deepfocus.feedlab" -> "FeedLab"
        else -> pkg.substringAfterLast('.')
    }
}
