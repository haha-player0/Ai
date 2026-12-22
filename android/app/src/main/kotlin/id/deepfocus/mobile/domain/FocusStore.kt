package id.deepfocus.mobile.domain

import android.content.Context
import android.content.SharedPreferences
import android.os.SystemClock
import android.provider.Settings
import kotlin.math.max
import kotlin.math.min

enum class FocusMode(val displayName: String, val subtitle: String) {
    BELAJAR("Belajar", "Blokir feed sosial, streaming & belanja"),
    RISET("Riset", "Fokus bacaan & referensi akademik"),
    NONTON("Nonton", "Izinkan streaming, tetap jaga dari video pendek"),
    ISTIRAHAT("Istirahat", "Melonggarkan pengingat sementara");

    companion object {
        fun fromName(raw: String?): FocusMode =
            entries.firstOrNull { it.name == raw || it.displayName == raw } ?: BELAJAR
    }
}

data class FocusSnapshot(
    val isActive: Boolean,
    val isOnBreak: Boolean,
    val mode: FocusMode,
    val configuredMinutes: Int,
    val breakBudgetMinutes: Int,
    val remainingMillis: Long,
    val breakRemainingMillis: Long,
    val lockRemainingMillis: Long,
    val elapsedMinutes: Double,
    val runStreak: Int,
    val moves: Int,
    val warns: Int,
    val locks: Int,
    val overrides: Int,
    val pageAlerts: Int,
    val notifTotal: Int,
    val notifUrgent: Int,
    val notifLow: Int,
    val notifHeld: Int,
    val waTotal: Int,
    val waUrgent: Int,
    val waHeld: Int,
    val errors: Int,
    val fragmentationIndex: Double?,
    val lastSummary: String?
)

/**
 * Local-only focus session state and counters using monotonic elapsedRealtime + BOOT_COUNT.
 * Maintains separate per-session counters (for accurate Fragmentation Index & summaries)
 * alongside cumulative counters since last reset.
 */
object FocusStore {
    const val FEED_LOCK_DURATION_MS = FocusPolicyMath.FEED_LOCK_DURATION_MS
    const val WARN_THRESHOLD = FocusPolicyMath.WARN_THRESHOLD
    const val RESTRICT_THRESHOLD = FocusPolicyMath.RESTRICT_THRESHOLD

    private val SESSION_KEYS = listOf(
        "session_moves",
        "session_warn",
        "session_locks",
        "session_override",
        "session_pages",
        "session_urgent",
        "session_held"
    )

    fun now(): Long = SystemClock.elapsedRealtime()

    fun prefs(context: Context): SharedPreferences =
        context.applicationContext.getSharedPreferences("focus", Context.MODE_PRIVATE)

    fun bootCount(context: Context): Int =
        Settings.Global.getInt(context.contentResolver, Settings.Global.BOOT_COUNT, -1)

    fun priorityContacts(context: Context): String =
        prefs(context).getString("priority_contacts", "") ?: ""

    fun setPriorityContacts(context: Context, contacts: String) {
        prefs(context).edit().putString("priority_contacts", contacts.take(500)).apply()
    }

    fun remainingMillis(context: Context): Long {
        val p = prefs(context)
        if (p.getInt("boot", -2) != bootCount(context)) return 0L
        val end = p.getLong("end", 0L)
        if (end <= 0L) return 0L
        val left = end - now()
        if (left <= 0L) {
            finalizeExpiredSession(context)
            return 0L
        }
        return left
    }

    fun isActivelyMonitoring(context: Context): Boolean {
        val p = prefs(context)
        return remainingMillis(context) > 0L && p.getLong("pause", 0L) <= now()
    }

    fun mode(context: Context): FocusMode =
        FocusMode.fromName(prefs(context).getString("mode", FocusMode.BELAJAR.name))

    fun setMode(context: Context, mode: FocusMode) {
        prefs(context).edit().putString("mode", mode.name).apply()
    }

    fun setConfiguredMinutes(context: Context, minutes: Int) {
        val clamped = minutes.coerceIn(1, 180)
        prefs(context).edit().putInt("minutes", clamped).apply()
    }

    fun setBreakBudgetMinutes(context: Context, minutes: Int) {
        val clamped = minutes.coerceIn(1, 30)
        prefs(context).edit().putInt("break_budget_min", clamped).apply()
    }

    fun startSession(context: Context) {
        val p = prefs(context)
        val minutes = p.getInt("minutes", 25).coerceIn(1, 180)
        val breakMin = p.getInt("break_budget_min", 5).coerceIn(1, 30)
        val nowMs = now()
        SessionDigest.clear()
        val ed = p.edit()
            .putInt("boot", bootCount(context))
            .putLong("start", nowMs)
            .putLong("end", nowMs + minutes * 60_000L)
            .putLong("pause", 0L)
            .putLong("break_left_ms", breakMin * 60_000L)
            .putLong("lock", 0L)
            .putInt("run", 0)
            .putString("feed", "")
            .putLong("last_feed_ms", 0L)
            .putLong("left_feed_ms", 0L)
        for (k in SESSION_KEYS) ed.putInt(k, 0)
        ed.apply()
        FocusNotifier.showActive(context, mode(context), minutes)
    }

    fun stopSession(context: Context) {
        FocusNotifier.cancel(context)
        val p = prefs(context)
        val startMs = p.getLong("start", 0L)
        val endMs = p.getLong("end", 0L)
        val nowMs = now()
        val elapsedMin = if (startMs > 0L && endMs > startMs) {
            max(1, ((min(nowMs, endMs) - startMs) / 60_000L).toInt())
        } else {
            0
        }
        val summary = if (elapsedMin > 0) {
            val w = count(context, "session_warn")
            val l = count(context, "session_locks")
            val pg = count(context, "session_pages")
            val h = count(context, "session_held")
            "Sesi terakhir · $elapsedMin menit, $w peringatan, $l jeda feed, $pg pengingat halaman, $h promo ditunda."
        } else {
            p.getString("last_summary", null)
        }
        p.edit()
            .putLong("start", 0L)
            .putLong("end", 0L)
            .putLong("pause", 0L)
            .putLong("lock", 0L)
            .putInt("run", 0)
            .putString("feed", "")
            .putLong("last_feed_ms", 0L)
            .putLong("left_feed_ms", 0L)
            .putString("last_summary", summary)
            .apply()
    }

    private fun finalizeExpiredSession(context: Context) {
        val p = prefs(context)
        if (p.getLong("end", 0L) > 0L) {
            stopSession(context)
        }
    }

    fun toggleBreak(context: Context) {
        val p = prefs(context)
        val nowMs = now()
        val remaining = remainingMillis(context)
        if (remaining <= 0L) return
        val pauseEnd = p.getLong("pause", 0L)
        resetStreak(context)
        if (pauseEnd > nowMs) {
            val unused = max(0L, pauseEnd - nowMs)
            p.edit()
                .putLong("pause", 0L)
                .putLong("break_left_ms", unused)
                .putLong("lock", 0L)
                .apply()
        } else {
            val budget = p.getLong("break_left_ms", p.getInt("break_budget_min", 5) * 60_000L)
            if (budget <= 0L) return
            val targetPauseEnd = min(p.getLong("end", nowMs), nowMs + budget)
            p.edit()
                .putLong("pause", targetPauseEnd)
                .putLong("break_left_ms", 0L)
                .putLong("lock", 0L)
                .apply()
        }
    }

    fun count(context: Context, key: String): Int = prefs(context).getInt(key, 0)

    fun inc(context: Context, key: String) {
        val p = prefs(context)
        val ed = p.edit().putInt(key, p.getInt(key, 0) + 1)
        val sessionKey = "session_$key"
        if (sessionKey in SESSION_KEYS) {
            ed.putInt(sessionKey, p.getInt(sessionKey, 0) + 1)
        }
        ed.apply()
    }

    fun resetStreak(context: Context) {
        prefs(context).edit()
            .putInt("run", 0)
            .putString("feed", "")
            .putLong("last_feed_ms", 0L)
            .putLong("left_feed_ms", 0L)
            .apply()
    }

    /**
     * Marks transient exit from a short-video feed (e.g. app switcher/launcher).
     * Streak is preserved only if the user enters another short-video feed within
     * FocusPolicyMath.CROSS_FEED_LEAVE_GRACE_MS; otherwise nextMove starts fresh at 1.
     */
    fun markTransientFeedExit(context: Context) {
        val p = prefs(context)
        if (p.getInt("run", 0) > 0 && p.getLong("left_feed_ms", 0L) == 0L) {
            p.edit().putLong("left_feed_ms", now()).apply()
        }
    }

    fun recordShortFeedMove(context: Context, packageName: String): Int {
        val p = prefs(context)
        val nowMs = now()
        val transition = FocusPolicyMath.nextMove(
            currentStreak = p.getInt("run", 0),
            lastFeedPkg = p.getString("feed", "") ?: "",
            lastFeedMoveMs = p.getLong("last_feed_ms", 0L),
            leftFeedMs = p.getLong("left_feed_ms", 0L),
            newPkg = packageName,
            nowMs = nowMs,
            restrictEnabled = p.getBoolean("restrict", true)
        )

        inc(context, "moves")
        if (transition.triggeredWarn) inc(context, "warn")
        if (transition.triggeredRestrict) inc(context, "locks")

        val ed = p.edit()
            .putInt("run", transition.newStreak)
            .putString("feed", if (transition.triggeredRestrict) "" else packageName)
            .putLong("last_feed_ms", if (transition.triggeredRestrict) 0L else nowMs)
            .putLong("left_feed_ms", 0L)
        if (transition.triggeredRestrict) {
            ed.putLong("lock", transition.lockUntilMs)
        }
        ed.apply()

        return if (transition.triggeredRestrict) RESTRICT_THRESHOLD else transition.newStreak
    }

    fun clearLock(context: Context, countAsOverride: Boolean) {
        prefs(context).edit().putLong("lock", 0L).apply()
        if (countAsOverride) inc(context, "override")
    }

    fun clearAllLocalData(context: Context) {
        FocusNotifier.cancel(context)
        SessionDigest.clear()
        prefs(context).edit().clear().apply()
    }

    fun snapshot(context: Context): FocusSnapshot {
        val remaining = remainingMillis(context)
        val p = prefs(context)
        val nowMs = now()
        val active = remaining > 0L
        val pauseEnd = p.getLong("pause", 0L)
        val onBreak = active && pauseEnd > nowMs
        val lockEnd = p.getLong("lock", 0L)
        val lockRem = if (active && lockEnd > nowMs) min(remaining, lockEnd - nowMs) else 0L
        val startMs = p.getLong("start", 0L)
        val elapsedMin = if (active && startMs > 0L) max(0.0, (nowMs - startMs) / 60_000.0) else 0.0

        val fragIndex = if (active) {
            FocusPolicyMath.fragmentationIndex(
                sessionUrgent = count(context, "session_urgent"),
                sessionWarns = count(context, "session_warn"),
                sessionLocks = count(context, "session_locks"),
                sessionPageAlerts = count(context, "session_pages"),
                elapsedMinutes = elapsedMin
            )
        } else {
            null
        }

        return FocusSnapshot(
            isActive = active,
            isOnBreak = onBreak,
            mode = mode(context),
            configuredMinutes = p.getInt("minutes", 25).coerceIn(1, 180),
            breakBudgetMinutes = p.getInt("break_budget_min", 5).coerceIn(1, 30),
            remainingMillis = remaining,
            breakRemainingMillis = if (onBreak) {
                pauseEnd - nowMs
            } else {
                p.getLong("break_left_ms", p.getInt("break_budget_min", 5) * 60_000L)
            },
            lockRemainingMillis = lockRem,
            elapsedMinutes = elapsedMin,
            runStreak = count(context, "run"),
            moves = count(context, "moves"),
            warns = count(context, "warn"),
            locks = count(context, "locks"),
            overrides = count(context, "override"),
            pageAlerts = count(context, "pages"),
            notifTotal = count(context, "total"),
            notifUrgent = count(context, "urgent"),
            notifLow = count(context, "low"),
            notifHeld = count(context, "held"),
            waTotal = count(context, "wa_total"),
            waUrgent = count(context, "wa_urgent"),
            waHeld = count(context, "wa_held"),
            errors = count(context, "errors"),
            fragmentationIndex = fragIndex,
            lastSummary = p.getString("last_summary", null)
        )
    }
}
