package id.deepfocus.mobile.domain

import java.util.Collections

data class DigestItem(
    val id: Long,
    val appLabel: String,
    val categoryLabel: String,
    val scorePercent: Int,
    val wasSnoozed: Boolean,
    val timestampMillis: Long
)

/**
 * Strictly in-memory session digest of classified/snoozed notifications.
 * Never persisted to SharedPreferences or SQLite, preserving DeepFocus's privacy guarantee.
 */
object SessionDigest {
    private const val MAX_ITEMS = 60
    private val items = Collections.synchronizedList(mutableListOf<DigestItem>())
    private var nextId = 1L

    fun record(
        appLabel: String,
        categoryLabel: String,
        score: Double,
        wasSnoozed: Boolean
    ) {
        synchronized(items) {
            items.add(
                0,
                DigestItem(
                    id = nextId++,
                    appLabel = appLabel,
                    categoryLabel = categoryLabel,
                    scorePercent = (score * 100.0).toInt().coerceIn(0, 100),
                    wasSnoozed = wasSnoozed,
                    timestampMillis = System.currentTimeMillis()
                )
            )
            if (items.size > MAX_ITEMS) {
                items.removeAt(items.lastIndex)
            }
        }
    }

    fun snapshot(): List<DigestItem> = synchronized(items) { items.toList() }

    fun clear() {
        synchronized(items) { items.clear() }
    }
}
