package id.deepfocus.mobile

import id.deepfocus.mobile.domain.WhatsAppHelper
import id.deepfocus.mobile.ml.UrgencyClassifier
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.BeforeClass
import org.junit.Test
import java.io.File

class WhatsAppGateTest {

    companion object {
        private lateinit var urgency: UrgencyClassifier

        @JvmStatic
        @BeforeClass
        fun loadModel() {
            val assetsDir = listOf(
                File("src/main/assets"),
                File("app/src/main/assets")
            ).first { it.isDirectory }
            val bundle = JSONObject(File(assetsDir, "attention.json").readText(Charsets.UTF_8))
            urgency = UrgencyClassifier(bundle)
        }
    }

    @Test
    fun detectsWhatsAppAndWhatsAppBusinessPackages() {
        assertTrue(WhatsAppHelper.isWhatsAppPackage("com.whatsapp"))
        assertTrue(WhatsAppHelper.isWhatsAppPackage("com.whatsapp.w4b"))
        assertFalse(WhatsAppHelper.isWhatsAppPackage("com.instagram.android"))
    }

    @Test
    fun extractsLatestMessageFromGroupAndMessagingStyle() {
        val (sender, body) = WhatsAppHelper.extractLatestMessage(
            rawTitle = "Grup Kelas AI (4 pesan)",
            rawText = "4 pesan baru",
            rawBigText = "",
            textLines = listOf("Ani: halo", "Budi: eh liat kucing oren ini ngakak"),
            messagingStyleLastText = "Budi: eh liat kucing oren ini ngakak"
        )
        assertEquals("Grup Kelas AI Budi", sender)
        assertEquals("eh liat kucing oren ini ngakak", body)
    }

    @Test
    fun ignoresWhatsAppSystemNoiseNotifications() {
        val d1 = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "WhatsApp",
            rawText = "Memeriksa pesan baru",
            snoozeEnabled = true
        )
        assertTrue(d1.ignoredAsNoise)

        val d2 = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "WhatsApp",
            rawText = "2 pesan dari 2 chat",
            snoozeEnabled = true
        )
        assertTrue(d2.ignoredAsNoise)
    }

    @Test
    fun whatsappVoiceAndVideoCallsAlwaysBypassSnooze() {
        val call = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "Andi",
            rawText = "Panggilan suara masuk",
            category = "call",
            snoozeEnabled = true
        )
        assertFalse(call.ignoredAsNoise)
        assertTrue(call.isPriorityBypass)
        assertFalse(call.shouldSnooze)
        assertEquals("Urgen (Panggilan WA)", call.digestLabel)
    }

    @Test
    fun priorityContactBypassesSnoozeEvenForCasualMessage() {
        val d = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "Ibu",
            rawText = "Nanti malam mau makan apa nak?",
            priorityContactsRaw = "Ibu, Ayah, Dosen Pembimbing",
            snoozeEnabled = true
        )
        assertTrue(d.isPriorityBypass)
        assertFalse(d.shouldSnooze)
        assertEquals("Urgen (Kontak Prioritas)", d.digestLabel)
    }

    @Test
    fun urgentWhatsAppMessagePassesImmediatelyEvenWithSnoozeOn() {
        val d = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "Grup Skripsi (2 pesan)",
            rawText = "Ketua: Sidang dimajukan, penguji udah di ruangan sekarang!",
            snoozeEnabled = true
        )
        assertFalse(d.ignoredAsNoise)
        assertFalse(d.shouldSnooze)
        assertEquals(0, d.urgencyResult?.classIndex)
    }

    @Test
    fun casualAndPromoWhatsAppMessagesAreSnoozedWhenOptedIn() {
        val meme = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "Grup Nongkrong (3 pesan)",
            rawText = "Budi: Liat kucing oren ini deh ngakak",
            snoozeEnabled = true
        )
        assertFalse(meme.ignoredAsNoise)
        assertTrue(meme.shouldSnooze)

        val promo = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "Toko Online",
            rawText = "PROMO KILAT! Diskon 90% berakhir 5 menit lagi, segera checkout!",
            snoozeEnabled = true
        )
        assertTrue(promo.shouldSnooze)
        assertEquals(2, promo.urgencyResult?.classIndex)

        // When snoozeEnabled = false, still classifies into digest but does NOT snooze
        val observeOnly = WhatsAppHelper.evaluate(
            classifier = urgency,
            rawTitle = "Grup Nongkrong",
            rawText = "Budi: Liat kucing oren ini deh ngakak",
            snoozeEnabled = false
        )
        assertFalse(observeOnly.shouldSnooze)
        assertEquals(2, observeOnly.urgencyResult?.classIndex)
    }
}
