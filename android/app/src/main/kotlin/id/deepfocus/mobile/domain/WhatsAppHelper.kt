package id.deepfocus.mobile.domain

import id.deepfocus.mobile.ml.UrgencyClassifier
import id.deepfocus.mobile.ml.UrgencyResult
import java.util.Locale

data class WhatsAppDecision(
    val ignoredAsNoise: Boolean,
    val isPriorityBypass: Boolean,
    val urgencyResult: UrgencyResult?,
    val shouldSnooze: Boolean,
    val digestLabel: String
)

/**
 * Pure JVM-testable helper for parsing Android WhatsApp / WhatsApp Business notifications
 * and deciding whether a message should pass immediately or be snoozed during focus.
 */
object WhatsAppHelper {
    val WHATSAPP_PACKAGES = setOf(
        "com.whatsapp",
        "com.whatsapp.w4b"
    )

    private val COUNT_SUFFIX_REGEX = Regex("""\s*\(\d+\s+(?:pesan|messages?|chats?)\)\s*$""", RegexOption.IGNORE_CASE)
    private val SUMMARY_NOISE_REGEX = Regex(
        """^(?:checking for new messages|memeriksa pesan baru|backing up messages|mencadangkan pesan|whatsapp web.*|\d+\s+(?:new\s+)?(?:messages?|pesan)(?:\s+from|\s+dari)?\s+\d+\s+chats?|panggilan tak terjawab|missed (?:voice|video) call)$""",
        RegexOption.IGNORE_CASE
    )
    private val CALL_TEXT_REGEX = Regex(
        """\b(incoming (?:voice|video) call|panggilan (?:suara|video) masuk|sedang menelepon|calling\.\.\.)\b""",
        RegexOption.IGNORE_CASE
    )

    fun isWhatsAppPackage(pkg: String): Boolean = pkg in WHATSAPP_PACKAGES

    /**
     * Strips WhatsApp unread count suffix like "Grup Skripsi (4 pesan)" -> "Grup Skripsi".
     */
    fun normalizeTitle(rawTitle: String): String =
        rawTitle.trim().replace(COUNT_SUFFIX_REGEX, "").trim()

    /**
     * Extracts the latest meaningful message text from a WhatsApp notification.
     * Handles MessagingStyle (latest message), InboxStyle stacked lines, group "Sender: msg" format,
     * and standard EXTRA_TEXT / EXTRA_BIG_TEXT.
     */
    fun extractLatestMessage(
        rawTitle: String,
        rawText: String,
        rawBigText: String,
        textLines: List<String> = emptyList(),
        messagingStyleLastText: String? = null
    ): Pair<String, String> {
        val cleanTitle = normalizeTitle(rawTitle)

        // 1. Prefer MessagingStyle latest message if available
        val candidate = when {
            !messagingStyleLastText.isNullOrBlank() -> messagingStyleLastText.trim()
            textLines.isNotEmpty() -> textLines.lastOrNull { it.isNotBlank() }?.trim() ?: ""
            rawBigText.isNotBlank() -> rawBigText.lines().lastOrNull { it.isNotBlank() }?.trim() ?: ""
            else -> rawText.trim()
        }

        // Strip group sender prefix "Budi: ayo mabar" -> sender="Budi", body="ayo mabar"
        val colonIdx = candidate.indexOf(": ")
        return if (colonIdx in 1..40) {
            val inlineSender = candidate.substring(0, colonIdx).trim()
            val body = candidate.substring(colonIdx + 2).trim()
            "$cleanTitle $inlineSender".trim() to body
        } else {
            cleanTitle to candidate
        }
    }

    fun isSystemStatusNoise(text: String): Boolean {
        val t = text.trim()
        if (t.isEmpty()) return true
        return SUMMARY_NOISE_REGEX.matches(t)
    }

    fun isWhatsAppCall(title: String, body: String, category: String?, hasFullScreenIntent: Boolean): Boolean {
        if (category == "call" || hasFullScreenIntent) return true
        return CALL_TEXT_REGEX.containsMatchIn("$title $body")
    }

    fun parsePriorityContacts(raw: String): List<String> =
        raw.split(",", "\n", ";")
            .map { it.trim().lowercase(Locale.ROOT) }
            .filter { it.length >= 2 }

    fun isPrioritySender(senderContext: String, priorityContactsRaw: String): Boolean {
        val contacts = parsePriorityContacts(priorityContactsRaw)
        if (contacts.isEmpty()) return false
        val hay = senderContext.lowercase(Locale.ROOT)
        return contacts.any { contact -> hay.contains(contact) }
    }

    /**
     * Evaluates a WhatsApp message during an active focus session.
     * - Calls and priority contacts ALWAYS pass immediately.
     * - Urgent messages (class 0, incident/OTP/medical, or low confidence < 0.55) ALWAYS pass immediately.
     * - Non-urgent messages (Penting–tunda or Tidak penting with confidence >= 0.55) are snoozed
     *   ONLY when snoozeEnabled is true.
     */
    fun evaluate(
        classifier: UrgencyClassifier,
        rawTitle: String,
        rawText: String,
        rawBigText: String = "",
        textLines: List<String> = emptyList(),
        messagingStyleLastText: String? = null,
        category: String? = null,
        hasFullScreenIntent: Boolean = false,
        priorityContactsRaw: String = "",
        snoozeEnabled: Boolean = false
    ): WhatsAppDecision {
        val (senderContext, body) = extractLatestMessage(
            rawTitle = rawTitle,
            rawText = rawText,
            rawBigText = rawBigText,
            textLines = textLines,
            messagingStyleLastText = messagingStyleLastText
        )

        if (isWhatsAppCall(rawTitle, body, category, hasFullScreenIntent)) {
            return WhatsAppDecision(
                ignoredAsNoise = false,
                isPriorityBypass = true,
                urgencyResult = null,
                shouldSnooze = false,
                digestLabel = "Urgen (Panggilan WA)"
            )
        }

        if (isSystemStatusNoise(body)) {
            return WhatsAppDecision(
                ignoredAsNoise = true,
                isPriorityBypass = false,
                urgencyResult = null,
                shouldSnooze = false,
                digestLabel = ""
            )
        }

        if (isPrioritySender(senderContext, priorityContactsRaw)) {
            return WhatsAppDecision(
                ignoredAsNoise = false,
                isPriorityBypass = true,
                urgencyResult = null,
                shouldSnooze = false,
                digestLabel = "Urgen (Kontak Prioritas)"
            )
        }

        val safeBody = if (body.length > 1200) body.take(1200) else body
        val result = classifier.classifyManual(
            rawText = safeBody,
            isPriorityContact = false,
            isOnBreak = false
        )

        // Conservative: only snooze when user opted in AND classifier is confident it can wait
        val canDefer = !result.shouldDeliverNow && result.classIndex in setOf(1, 2)
        val shouldSnooze = snoozeEnabled && canDefer

        return WhatsAppDecision(
            ignoredAsNoise = false,
            isPriorityBypass = false,
            urgencyResult = result,
            shouldSnooze = shouldSnooze,
            digestLabel = result.label
        )
    }
}
