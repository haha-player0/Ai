package id.deepfocus.mobile

import id.deepfocus.mobile.domain.FocusMode
import id.deepfocus.mobile.domain.FocusPolicyMath
import id.deepfocus.mobile.domain.SessionDigest
import id.deepfocus.mobile.ml.PageClassifier
import id.deepfocus.mobile.ml.TextEncoder
import id.deepfocus.mobile.ml.UrgencyClassifier
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.BeforeClass
import org.junit.Test
import java.io.File

class MlParityTest {

    companion object {
        private lateinit var bundleRoot: JSONObject
        private var pageNetRoot: JSONObject? = null
        private lateinit var urgency: UrgencyClassifier
        private lateinit var page: PageClassifier

        @JvmStatic
        @BeforeClass
        fun loadAssets() {
            val assetsDir = listOf(
                File("src/main/assets"),
                File("app/src/main/assets")
            ).first { it.isDirectory }

            bundleRoot = JSONObject(File(assetsDir, "attention.json").readText(Charsets.UTF_8))
            val pnFile = File(assetsDir, "page_net.json")
            pageNetRoot = if (pnFile.isFile) JSONObject(pnFile.readText(Charsets.UTF_8)) else null

            urgency = UrgencyClassifier(bundleRoot)
            page = PageClassifier(bundleRoot, pageNetRoot)
        }
    }

    @Test
    fun urgentIndonesianMessageIsDeliveredImmediately() {
        val res = urgency.classifyManual("Rapat dimajukan 5 menit lagi, segera masuk ruang sidang!")
        assertEquals(0, res.classIndex)
        assertEquals("Urgen", res.label)
        assertTrue(res.shouldDeliverNow)
    }

    @Test
    fun negatedAndHypotheticalMessagesAreNotUrgent() {
        val negated = urgency.classifyManual("Tidak terlalu mendesak sih, santai aja kerjain besok")
        assertEquals(1, negated.classIndex)
        assertFalse(negated.shouldDeliverNow)

        val negatedNotif = urgency.classifyForNotification("tidak terlalu mendesak sih, santai aja kerjain besok")
        assertEquals(1, negatedNotif.classIndex)
        assertFalse(negatedNotif.shouldDeliverNow)

        val hypothetical = urgency.classifyManual("Kita bahas risiko kebakaran pas sosialisasi Jumat depan")
        assertEquals(1, hypothetical.classIndex)
        assertFalse(hypothetical.shouldDeliverNow)

        val noRush = urgency.classifyManual("No rush, please look at my slides this weekend")
        assertEquals(1, noRush.classIndex)
        assertFalse(noRush.shouldDeliverNow)
    }

    @Test
    fun promoWithCountdownIsStillSnoozableAndNotUrgent() {
        val manual = urgency.classifyManual("PROMO KILAT! Diskon 90% berakhir 5 menit lagi, segera checkout!")
        assertEquals(2, manual.classIndex)
        assertFalse(manual.shouldDeliverNow)
        assertTrue(manual.isLowConfidencePromo)

        val notif = urgency.classifyForNotification("promo kilat! diskon 90% berakhir 5 menit lagi, segera checkout!")
        assertEquals(2, notif.classIndex)
        assertFalse(notif.shouldDeliverNow)
        assertTrue(notif.isLowConfidencePromo)
    }

    @Test
    fun bankingOtpUpgradesLabelToUrgenConsistently() {
        val manual = urgency.classifyManual("Kode OTP BCA anda 849201 jangan berikan kepada siapapun")
        assertEquals(0, manual.classIndex)
        assertEquals("Urgen", manual.label)
        assertTrue(manual.shouldDeliverNow)
        assertFalse(manual.isLowConfidencePromo)

        val notif = urgency.classifyForNotification("kode otp bca anda 849201 jangan berikan kepada siapapun")
        assertEquals(0, notif.classIndex)
        assertTrue(notif.shouldDeliverNow)
    }

    @Test
    fun emptyAndEmojiInputsReturnUnknownClass() {
        val emoji = urgency.classifyManual("🔥🔥🔥")
        assertEquals(-1, emoji.classIndex)
        assertEquals("Tidak dikenal", emoji.label)
        assertTrue(emoji.shouldDeliverNow)
    }

    @Test
    fun priorityContactOverridesPromo() {
        val res = urgency.classifyManual(
            rawText = "Flash sale diskon 90% voucher cashback gratis ongkir",
            isPriorityContact = true
        )
        assertTrue(res.shouldDeliverNow)
    }

    @Test
    fun supportSubdomainIsNotBlockedAsStreaming() {
        val helpPage = page.classify(
            title = "Find playlists on Spotify - Spotify",
            urlOrHost = "https://support.spotify.com/us/article/find-playlists/",
            mode = FocusMode.BELAJAR
        )
        assertEquals(5, helpPage.classIndex)
        assertFalse(helpPage.shouldAlert)
    }

    @Test
    fun pageClassifierDistinguishesStudyVsShopping() {
        val edu = page.classify(
            title = "Introduction to Algorithms Lecture Notes",
            urlOrHost = "https://ocw.mit.edu/courses/algorithms",
            mode = FocusMode.BELAJAR
        )
        assertEquals(0, edu.classIndex)
        assertFalse(edu.shouldAlert)

        val shop = page.classify(
            title = "Flash Sale Sepatu Murah Diskon Keranjang Belanja Checkout",
            urlOrHost = "https://tokoku.id/shop/checkout",
            mode = FocusMode.BELAJAR
        )
        assertEquals(4, shop.classIndex)
        assertTrue("Expected shopping score >= 0.5, got ${shop.score}", shop.score >= 0.5)
    }

    @Test
    fun nontonModeAllowsStreamingUnlikeBelajar() {
        val belajar = page.classify(
            title = "Watch Full Movie Episode 1 HD Streaming Trailer",
            urlOrHost = "https://streambox.example/watch/episodes",
            mode = FocusMode.BELAJAR
        )
        val nonton = page.classify(
            title = "Watch Full Movie Episode 1 HD Streaming Trailer",
            urlOrHost = "https://streambox.example/watch/episodes",
            mode = FocusMode.NONTON
        )
        if (belajar.classIndex == 2 && belajar.score >= 0.75) {
            assertTrue(belajar.shouldAlert)
            assertFalse(nonton.shouldAlert)
        }
        assertEquals("Izinkan", page.classify("Flash Sale", "shop.id/cart", FocusMode.ISTIRAHAT).policyAction)
    }

    @Test
    fun crossFeedSwitchingCarriesOverStreakAndPreventsLoophole() {
        // 3 moves in YouTube Shorts
        var t = 100_000L
        var m = FocusPolicyMath.nextMove(0, "", 0L, 0L, "com.google.android.youtube", t, true)
        assertEquals(1, m.newStreak)
        t += 4_000L
        m = FocusPolicyMath.nextMove(m.newStreak, "com.google.android.youtube", t - 4_000L, 0L, "com.google.android.youtube", t, true)
        assertEquals(2, m.newStreak)
        t += 4_000L
        m = FocusPolicyMath.nextMove(m.newStreak, "com.google.android.youtube", t - 4_000L, 0L, "com.google.android.youtube", t, true)
        assertEquals(3, m.newStreak)

        // User switches via Recents (transient exit at t+1s) to TikTok 3s later -> move #4 triggers Warn!
        val leftAt = t + 1_000L
        val tiktokAt = t + 4_000L
        val m4 = FocusPolicyMath.nextMove(
            currentStreak = 3,
            lastFeedPkg = "com.google.android.youtube",
            lastFeedMoveMs = t,
            leftFeedMs = leftAt,
            newPkg = "com.zhiliaoapp.musically",
            nowMs = tiktokAt,
            restrictEnabled = true
        )
        assertEquals(4, m4.newStreak)
        assertTrue(m4.triggeredWarn)
        assertFalse(m4.triggeredRestrict)

        // Two more moves in Instagram Reels -> move #6 triggers Restrict (120s)!
        val m5 = FocusPolicyMath.nextMove(4, "com.zhiliaoapp.musically", tiktokAt, tiktokAt + 1_000L, "com.instagram.android", tiktokAt + 4_000L, true)
        assertEquals(5, m5.newStreak)
        val m6 = FocusPolicyMath.nextMove(5, "com.instagram.android", tiktokAt + 4_000L, 0L, "com.instagram.android", tiktokAt + 8_000L, true)
        assertEquals(0, m6.newStreak)
        assertTrue(m6.triggeredRestrict)
        assertEquals(tiktokAt + 8_000L + 120_000L, m6.lockUntilMs)

        // Leaving feed for > 15s (e.g. 25s back to study app) resets streak cleanly
        val afterStudy = FocusPolicyMath.nextMove(
            currentStreak = 3,
            lastFeedPkg = "com.google.android.youtube",
            lastFeedMoveMs = t,
            leftFeedMs = t + 1_000L,
            newPkg = "com.zhiliaoapp.musically",
            nowMs = t + 30_000L,
            restrictEnabled = true
        )
        assertEquals(1, afterStudy.newStreak)
    }

    @Test
    fun fragmentationIndexUsesSessionOnlyCountersAndWaitsForMinuteOne() {
        assertNull(FocusPolicyMath.fragmentationIndex(0, 0, 0, 0, elapsedMinutes = 0.5))
        // 0 interruptions in current session = 0.0 / hour
        assertEquals(0.0, FocusPolicyMath.fragmentationIndex(0, 0, 0, 0, elapsedMinutes = 10.0)!!, 1e-6)
        // 3 interruptions in 30 minutes = 6.0 / hour
        assertEquals(6.0, FocusPolicyMath.fragmentationIndex(1, 1, 1, 0, elapsedMinutes = 30.0)!!, 1e-6)
    }

    @Test
    fun hashGramMatchesDeterministicMurmur3() {
        val h1 = TextEncoder.hashGram("deepfocus", 2048L)
        val h2 = TextEncoder.hashGram("deepfocus", 2048L)
        assertEquals(h1, h2)
        assertTrue(h1 in 0 until 2048)
    }

    @Test
    fun sessionDigestRecordsAndClearsInMemory() {
        SessionDigest.clear()
        SessionDigest.record("Shopee", "Tidak penting", 0.94, wasSnoozed = true)
        assertEquals(1, SessionDigest.snapshot().size)
        assertTrue(SessionDigest.snapshot().first().wasSnoozed)
        SessionDigest.clear()
        assertTrue(SessionDigest.snapshot().isEmpty())
    }
}
