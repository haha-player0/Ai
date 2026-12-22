package id.deepfocus.mobile

import id.deepfocus.mobile.domain.FeedSurfaceRules
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FeedSurfaceRulesTest {

    @Test
    fun recognizesModernYouTubeInstagramTikTokFeedLabels() {
        assertTrue(FeedSurfaceRules.isFeedLabel("Shorts"))
        assertTrue(FeedSurfaceRules.isFeedLabel("Shorts, selected"))
        assertTrue(FeedSurfaceRules.isFeedLabel("Shorts, tab 2 of 5"))
        assertTrue(FeedSurfaceRules.isFeedLabel("Reels, dipilih"))
        assertTrue(FeedSurfaceRules.isFeedLabel("For You"))
        assertTrue(FeedSurfaceRules.isFeedLabel("Untuk Anda"))
        assertFalse(FeedSurfaceRules.isFeedLabel("Home"))
        assertFalse(FeedSurfaceRules.isFeedLabel("Marketplace"))
    }

    @Test
    fun excludesNonFeedTabsAndPanels() {
        assertTrue(FeedSurfaceRules.isExcludedLabel("Marketplace"))
        assertTrue(FeedSurfaceRules.isExcludedLabel("Shop, tab 3 of 5"))
        assertTrue(FeedSurfaceRules.isExcludedLabel("Profile, selected"))
        assertTrue(FeedSurfaceRules.isExcludedLabel("Komentar"))
        assertTrue(FeedSurfaceRules.isExcludedPanelId("com.google.android.youtube:id/watch_while_time_bar"))
        assertTrue(FeedSurfaceRules.isExcludedPanelId("com.instagram.android:id/comments_container"))
        assertFalse(FeedSurfaceRules.isExcludedPanelId("com.google.android.youtube:id/reel_recycler"))
    }

    @Test
    fun recognizesExpandedFeedViewIdsAndShortVideoActions() {
        assertTrue(FeedSurfaceRules.isFeedViewId("com.google.android.youtube:id/reel_recycler"))
        assertTrue(FeedSurfaceRules.isFeedViewId("com.google.android.youtube:id/reel_watch_fragment_root"))
        assertTrue(FeedSurfaceRules.isFeedViewId("com.instagram.android:id/clips_video_container"))
        assertTrue(FeedSurfaceRules.isShortVideoAction("Like this video"))
        assertTrue(FeedSurfaceRules.isShortVideoAction("Komentar"))
        assertTrue(FeedSurfaceRules.isShortVideoAction("Remix"))
        assertTrue(FeedSurfaceRules.isTikTokPackage("com.zhiliaoapp.musically"))
        assertTrue(FeedSurfaceRules.isTikTokPackage("com.ss.android.ugc.trill"))
        assertTrue(FeedSurfaceRules.isTikTokPackage("com.zhiliaoapp.musically.go"))
    }

    @Test
    fun filtersUsefulAnchorTextForObfuscatedApps() {
        assertTrue(FeedSurfaceRules.isUsefulAnchorText("@belajar_coding tips cepat python"))
        assertFalse(FeedSurfaceRules.isUsefulAnchorText("12.4K"))
        assertFalse(FeedSurfaceRules.isUsefulAnchorText("0:15"))
        assertFalse(FeedSurfaceRules.isUsefulAnchorText("Shorts"))
        assertFalse(FeedSurfaceRules.isUsefulAnchorText("Like"))
    }
}
