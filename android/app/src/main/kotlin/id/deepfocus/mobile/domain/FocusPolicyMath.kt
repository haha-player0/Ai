package id.deepfocus.mobile.domain

import kotlin.math.max

/**
 * Pure JVM-testable state machine for short-form video streak tracking & Fragmentation Index.
 * Prevents the cross-feed doomscrolling loophole (YouTube Shorts -> TikTok -> IG Reels)
 * while resetting streak when the user genuinely returns to non-feed tasks or takes a break.
 */
object FocusPolicyMath {
    const val WARN_THRESHOLD = 4
    const val RESTRICT_THRESHOLD = 6
    const val FEED_LOCK_DURATION_MS = 120_000L
    const val CROSS_FEED_WINDOW_MS = 60_000L
    const val CROSS_FEED_LEAVE_GRACE_MS = 15_000L

    data class MoveTransition(
        val newStreak: Int,
        val triggeredWarn: Boolean,
        val triggeredRestrict: Boolean,
        val lockUntilMs: Long
    )

    fun nextMove(
        currentStreak: Int,
        lastFeedPkg: String,
        lastFeedMoveMs: Long,
        leftFeedMs: Long,
        newPkg: String,
        nowMs: Long,
        restrictEnabled: Boolean
    ): MoveTransition {
        val sameFeed = newPkg == lastFeedPkg && lastFeedPkg.isNotEmpty()
        val withinCrossFeedWindow = currentStreak > 0 &&
            lastFeedMoveMs > 0L &&
            (nowMs - lastFeedMoveMs) <= CROSS_FEED_WINDOW_MS &&
            (leftFeedMs == 0L || (nowMs - leftFeedMs) <= CROSS_FEED_LEAVE_GRACE_MS)

        val next = if (sameFeed || withinCrossFeedWindow) currentStreak + 1 else 1
        val warn = next == WARN_THRESHOLD
        val restrict = next >= RESTRICT_THRESHOLD && restrictEnabled
        return MoveTransition(
            newStreak = if (restrict) 0 else next,
            triggeredWarn = warn,
            triggeredRestrict = restrict,
            lockUntilMs = if (restrict) nowMs + FEED_LOCK_DURATION_MS else 0L
        )
    }

    /**
     * Fragmentation Index = (urgent notifications + warnings + locks + page alerts) / session hours.
     * Returns null before minute 1 of the session to avoid unstable division by near-zero time.
     */
    fun fragmentationIndex(
        sessionUrgent: Int,
        sessionWarns: Int,
        sessionLocks: Int,
        sessionPageAlerts: Int,
        elapsedMinutes: Double
    ): Double? {
        if (elapsedMinutes < 1.0) return null
        val interruptions = max(0, sessionUrgent + sessionWarns + sessionLocks + sessionPageAlerts)
        return interruptions / (elapsedMinutes / 60.0)
    }
}
