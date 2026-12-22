package id.deepfocus.mobile.service

import android.app.Notification
import android.app.NotificationManager
import android.content.ComponentName
import android.content.Context
import android.os.Bundle
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import id.deepfocus.mobile.domain.FocusStore
import id.deepfocus.mobile.domain.SessionDigest
import id.deepfocus.mobile.domain.WhatsAppHelper
import id.deepfocus.mobile.ml.ModelRegistry
import java.util.Locale
import kotlin.math.min

/**
 * NotificationListenerService that classifies incoming notifications on-device
 * during active focus sessions:
 * 1. Dedicated WhatsApp & WhatsApp Business gate (MessagingStyle/group extraction,
 *    Priority Contacts bypass, Call bypass, and opt-in snoozing of non-urgent chats).
 * 2. General notification urgency scoring + opt-in promo snoozing (Shopee/Tokopedia/Lazada).
 */
class NotificationGateService : NotificationListenerService() {

    private val recentIds = LinkedHashSet<String>()
    private val waKeyCooldowns = HashMap<String, Long>()

    override fun onListenerConnected() {
        live = true
    }

    override fun onListenerDisconnected() {
        live = false
        requestRebind(ComponentName(this, NotificationGateService::class.java))
    }

    override fun onDestroy() {
        live = false
        super.onDestroy()
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?, rankingMap: RankingMap?) {
        val p = FocusStore.prefs(this)
        if (!FocusStore.isActivelyMonitoring(this) || sbn == null) return
        val n = sbn.notification ?: return
        if (sbn.isOngoing || (n.flags and Notification.FLAG_GROUP_SUMMARY) != 0) return

        val keyId = "${sbn.key}@${sbn.postTime}"
        if (!recentIds.add(keyId)) return
        if (recentIds.size > 256) {
            recentIds.iterator().let { if (it.hasNext()) { it.next(); it.remove() } }
        }

        val pkg = sbn.packageName
        val isWhatsApp = WhatsAppHelper.isWhatsAppPackage(pkg) ||
            (FeedWatchService.isTrustedFeedLab(this, pkg) && n.category == Notification.CATEGORY_MESSAGE)

        if (isWhatsApp) {
            if (!p.getBoolean("whatsapp_gate", true)) return
            handleWhatsAppNotification(sbn, n, rankingMap)
            return
        }

        if (!p.getBoolean("inbox", true)) return
        handleGeneralNotification(sbn, n, rankingMap)
    }

    private fun handleWhatsAppNotification(
        sbn: StatusBarNotification,
        n: Notification,
        rankingMap: RankingMap?
    ) {
        val p = FocusStore.prefs(this)
        val appLabel = when (sbn.packageName) {
            "com.whatsapp" -> "WhatsApp"
            "com.whatsapp.w4b" -> "WhatsApp Business"
            else -> "WhatsApp (FeedLab)"
        }

        try {
            val extras = n.extras ?: Bundle.EMPTY
            val rawTitle = extras.getCharSequence(Notification.EXTRA_TITLE, "")?.toString() ?: ""
            val rawText = extras.getCharSequence(Notification.EXTRA_TEXT, "")?.toString() ?: ""
            val rawBig = extras.getCharSequence(Notification.EXTRA_BIG_TEXT, "")?.toString() ?: ""
            val textLines = extras.getCharSequenceArray(Notification.EXTRA_TEXT_LINES)
                ?.map { it.toString() }
                ?: emptyList()
            val messagingLast = extractLastMessagingStyleText(extras)

            val decision = WhatsAppHelper.evaluate(
                classifier = ModelRegistry.urgency(this),
                rawTitle = rawTitle,
                rawText = rawText,
                rawBigText = rawBig,
                textLines = textLines,
                messagingStyleLastText = messagingLast,
                category = n.category,
                hasFullScreenIntent = n.fullScreenIntent != null,
                priorityContactsRaw = FocusStore.priorityContacts(this),
                snoozeEnabled = p.getBoolean("whatsapp_snooze", false)
            )

            if (decision.ignoredAsNoise) return

            FocusStore.inc(this, "total")
            FocusStore.inc(this, "wa_total")

            if (decision.isPriorityBypass || decision.urgencyResult?.classIndex == 0) {
                FocusStore.inc(this, "urgent")
                FocusStore.inc(this, "wa_urgent")
                val score = decision.urgencyResult?.score ?: 1.0
                SessionDigest.record(appLabel, decision.digestLabel, score, wasSnoozed = false)
                return
            }

            if (decision.urgencyResult?.classIndex == 2) {
                FocusStore.inc(this, "low")
            }

            val score = decision.urgencyResult?.score ?: 0.0
            if (!decision.shouldSnooze || !sbn.isClearable) {
                SessionDigest.record(appLabel, decision.digestLabel, score, wasSnoozed = false)
                return
            }

            // Respect DND bypass channels
            val ranking = Ranking()
            if (rankingMap != null && rankingMap.getRanking(sbn.key, ranking) &&
                ranking.channel?.canBypassDnd() == true
            ) {
                SessionDigest.record(appLabel, decision.digestLabel, score, wasSnoozed = false)
                return
            }

            val now = FocusStore.now()
            val prevCooldown = waKeyCooldowns[sbn.key] ?: 0L
            val delay = min(300_000L, FocusStore.remainingMillis(this))
            if (prevCooldown > now || delay < 1000L) {
                SessionDigest.record(appLabel, decision.digestLabel, score, wasSnoozed = false)
                return
            }

            snoozeNotification(sbn.key, delay)
            waKeyCooldowns[sbn.key] = now + 5_000L
            if (waKeyCooldowns.size > 128) waKeyCooldowns.clear()
            FocusStore.inc(this, "held")
            FocusStore.inc(this, "wa_held")
            SessionDigest.record(appLabel, decision.digestLabel, score, wasSnoozed = true)
        } catch (_: Exception) {
            FocusStore.inc(this, "errors")
        }
    }

    @Suppress("DEPRECATION")
    private fun extractLastMessagingStyleText(extras: Bundle): String? {
        val parcels = extras.getParcelableArray(Notification.EXTRA_MESSAGES) ?: return null
        for (i in parcels.indices.reversed()) {
            val b = parcels[i] as? Bundle ?: continue
            val text = b.getCharSequence("text")?.toString()?.trim()
            if (!text.isNullOrEmpty()) {
                val sender = b.getCharSequence("sender")?.toString()?.trim()
                return if (!sender.isNullOrEmpty()) "$sender: $text" else text
            }
        }
        return null
    }

    private fun handleGeneralNotification(
        sbn: StatusBarNotification,
        n: Notification,
        rankingMap: RankingMap?
    ) {
        val p = FocusStore.prefs(this)
        val appLabel = resolveAppLabel(sbn.packageName)

        try {
            val cat = n.category
            if (cat == Notification.CATEGORY_CALL ||
                cat == Notification.CATEGORY_ALARM ||
                cat == "emergency" ||
                n.fullScreenIntent != null
            ) {
                FocusStore.inc(this, "total")
                FocusStore.inc(this, "urgent")
                SessionDigest.record(appLabel, "Urgen (sistem)", 1.0, wasSnoozed = false)
                return
            }

            val extras = n.extras
            val title = extras?.getCharSequence(Notification.EXTRA_TITLE, "") ?: ""
            val body = extras?.getCharSequence(Notification.EXTRA_TEXT, "") ?: ""
            val big = extras?.getCharSequence(Notification.EXTRA_BIG_TEXT, "") ?: ""
            val combined = "$title $body $big".trim().lowercase(Locale.ROOT)
            if (combined.isEmpty()) return

            FocusStore.inc(this, "total")
            val safeText = if (combined.length > 1200) combined.take(1200) else combined
            val result = ModelRegistry.urgency(this).classifyForNotification(safeText)
            when (result.classIndex) {
                0 -> {
                    FocusStore.inc(this, "urgent")
                    SessionDigest.record(appLabel, result.label, result.score, wasSnoozed = false)
                    return
                }
                1 -> {
                    SessionDigest.record(appLabel, result.label, result.score, wasSnoozed = false)
                    return
                }
                2 -> {
                    FocusStore.inc(this, "low")
                }
            }

            val shouldAttemptSnooze = p.getBoolean("snooze", false) &&
                isSnoozablePromoPackage(this, sbn.packageName) &&
                sbn.isClearable &&
                (cat == null || cat == Notification.CATEGORY_PROMO || cat == Notification.CATEGORY_RECOMMENDATION) &&
                result.isLowConfidencePromo &&
                (n.actions == null || n.actions.isEmpty())

            if (!shouldAttemptSnooze) {
                SessionDigest.record(appLabel, result.label, result.score, wasSnoozed = false)
                return
            }

            val ranking = Ranking()
            if (rankingMap == null || !rankingMap.getRanking(sbn.key, ranking) ||
                ranking.importance >= NotificationManager.IMPORTANCE_HIGH ||
                ranking.userSentiment == Ranking.USER_SENTIMENT_POSITIVE ||
                ranking.channel == null ||
                ranking.channel.canBypassDnd()
            ) {
                SessionDigest.record(appLabel, result.label, result.score, wasSnoozed = false)
                return
            }

            val delay = min(300_000L, FocusStore.remainingMillis(this))
            val tag = sbn.packageName
            val boot = FocusStore.bootCount(this)
            val now = FocusStore.now()
            if ((p.getInt("snoozeBoot", -1) == boot && p.getLong("once.$tag", 0L) > now) || delay < 1000L) {
                SessionDigest.record(appLabel, result.label, result.score, wasSnoozed = false)
                return
            }

            snoozeNotification(sbn.key, delay)
            p.edit()
                .putInt("snoozeBoot", boot)
                .putLong("once.$tag", now + delay + 60_000L)
                .apply()
            FocusStore.inc(this, "held")
            SessionDigest.record(appLabel, result.label, result.score, wasSnoozed = true)
        } catch (_: Exception) {
            FocusStore.inc(this, "errors")
        }
    }

    private fun resolveAppLabel(pkg: String): String = try {
        val info = packageManager.getApplicationInfo(pkg, 0)
        packageManager.getApplicationLabel(info).toString()
    } catch (_: Exception) {
        pkg.substringAfterLast('.')
    }

    companion object {
        @Volatile
        var live: Boolean = false
            private set

        private val PROMO_PACKAGES = setOf(
            "com.shopee.id",
            "com.tokopedia.tkpd",
            "com.lazada.android"
        )

        fun isSnoozablePromoPackage(context: Context, pkg: String): Boolean =
            pkg in PROMO_PACKAGES || FeedWatchService.isTrustedFeedLab(context, pkg)
    }
}
