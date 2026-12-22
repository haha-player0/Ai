package id.deepfocus.mobile.ml

import org.json.JSONObject
import java.util.Locale
import kotlin.math.exp
import kotlin.math.ln1p
import kotlin.math.max
import kotlin.math.sqrt

data class UrgencyResult(
    val classIndex: Int,
    val label: String,
    val score: Double,
    val shouldDeliverNow: Boolean,
    val isLowConfidencePromo: Boolean
)

/**
 * Bilingual (Indonesian + English) Linear SVM urgency classifier with negation-aware
 * and promo-aware safety guardrails for both manual checks and live notifications.
 */
class UrgencyClassifier(bundleRoot: JSONObject) {
    private val encoder = TextEncoder.fromBundleJson(bundleRoot)
    private val labels = TextEncoder.jsonArrayToList(
        bundleRoot.getJSONObject("labels").getJSONArray("pesan")
    )
    private val localModel: LinearModel
    private val foreignModel: LinearModel

    init {
        val specs = bundleRoot.getJSONObject("specs")
        localModel = LinearModel(specs.getJSONObject("indonesia"))
        foreignModel = LinearModel(specs.getJSONObject("pesan"))
    }

    /**
     * Classifies a message for manual checking (matches extension/popup.js with improved guardrails).
     */
    fun classifyManual(
        rawText: String,
        isPriorityContact: Boolean = false,
        isOnBreak: Boolean = false
    ): UrgencyResult {
        val rawLower = rawText.lowercase(Locale.ROOT)
        val encoded = encoder.encodeInput(rawText)
        if (encoded.isEmpty()) {
            return UrgencyResult(
                classIndex = -1,
                label = "Tidak dikenal",
                score = 0.0,
                shouldDeliverNow = true,
                isLowConfidencePromo = false
            )
        }

        val negated = TextEncoder.isNegatedOrHypothetical(rawLower)
        val isPromoText = TextEncoder.PROMO_REGEX.containsMatchIn(rawLower)
        val isCriticalSafety = !negated && TextEncoder.CRITICAL_SAFETY_REGEX.containsMatchIn(rawLower)

        val model = pickModel(encoded)
        val probs = model.predictProbs(encoded)
        var idx = if (model.cutoff > 0.0 && probs[0] >= model.cutoff) {
            0
        } else {
            probs.indices.maxBy { probs[it] }
        }

        // Prevent negated/hypothetical messages (e.g. "bukan keadaan darurat", "no rush",
        // "risiko kebakaran pas sosialisasi") from falsely predicting Urgen.
        if (negated && idx == 0) {
            idx = 1
        }
        // Prevent promotional messages disguised with urgency words ("berakhir 5 menit lagi")
        // from falsely predicting Urgen unless critical safety (OTP/medical) is present.
        if (isPromoText && !isCriticalSafety && idx == 0) {
            idx = 2
        }

        var score = probs[idx]
        if (TextEncoder.isIncident(encoded) || isCriticalSafety) {
            idx = 0
            score = max(score, 0.90)
        }

        val softUrgentMatch = !negated && !isPromoText &&
            TextEncoder.SOFT_URGENCY_REGEX.containsMatchIn(rawLower)

        val allowNow = isPriorityContact ||
            isOnBreak ||
            idx == 0 ||
            (!isPromoText && !negated && score < 0.55) ||
            softUrgentMatch

        return UrgencyResult(
            classIndex = idx,
            label = labels.getOrElse(idx) { "Tidak dikenal" },
            score = score,
            shouldDeliverNow = allowNow,
            isLowConfidencePromo = idx == 2 && score >= 0.80 && isPromoText && !isCriticalSafety
        )
    }

    /**
     * Conservative classification for live Android NotificationListenerService.
     * Respects negation and promotional context so promos with countdowns are still
     * snoozable while genuine emergencies, OTPs, and security alerts always pass immediately.
     */
    fun classifyForNotification(rawLowerText: String): UrgencyResult {
        val rawLower = rawLowerText.lowercase(Locale.ROOT)
        val encoded = encoder.encodeInput(rawLower)
        if (encoded.isEmpty()) {
            return UrgencyResult(
                classIndex = -1,
                label = "Tidak dikenal",
                score = 0.0,
                shouldDeliverNow = true,
                isLowConfidencePromo = false
            )
        }

        val negated = TextEncoder.isNegatedOrHypothetical(rawLower)
        val isPromoText = TextEncoder.PROMO_REGEX.containsMatchIn(rawLower)
        val isCriticalSafety = !negated && TextEncoder.CRITICAL_SAFETY_REGEX.containsMatchIn(rawLower)

        if (isCriticalSafety || TextEncoder.isIncident(encoded)) {
            return UrgencyResult(
                classIndex = 0,
                label = labels[0],
                score = 1.0,
                shouldDeliverNow = true,
                isLowConfidencePromo = false
            )
        }

        val model = pickModel(encoded)
        val probs = model.predictProbs(encoded)

        val softUrgentMatch = !negated && !isPromoText &&
            TextEncoder.SOFT_URGENCY_REGEX.containsMatchIn(rawLower)

        val idx = when {
            softUrgentMatch -> 0
            negated -> if (probs[2] >= 0.80 && isPromoText) 2 else 1
            isPromoText && probs[2] >= 0.80 -> 2
            isPromoText -> 2
            probs[0] >= model.cutoff || probs[0] >= max(probs[1], probs[2]) -> 0
            probs[2] >= 0.80 -> 2
            else -> 1
        }

        val isSnoozablePromo = idx == 2 && isPromoText && (probs[2] >= 0.80 || !softUrgentMatch)
        return UrgencyResult(
            classIndex = idx,
            label = labels[idx],
            score = if (softUrgentMatch) max(probs[0], 0.85) else probs[idx],
            shouldDeliverNow = idx == 0,
            isLowConfidencePromo = isSnoozablePromo
        )
    }

    private fun pickModel(encoded: String): LinearModel {
        val enMatches = encoded.split(" ").toSet().count { it in encoder.englishWords }
        return if (enMatches >= 2) foreignModel else localModel
    }

    private class LinearModel(spec: JSONObject) {
        val width: Int = spec.getInt("width")
        val idf: DoubleArray = TextEncoder.unpackInt8(spec.getJSONArray("idf"))
        val coef: DoubleArray = TextEncoder.unpackInt8(spec.getJSONArray("coef"))
        val bias: DoubleArray = DoubleArray(3) { spec.getJSONArray("bias").getDouble(it) }
        val temp: Double = spec.getDouble("temp")
        val cutoff: Double = spec.getDouble("cutoff")

        fun predictProbs(encoded: String): DoubleArray {
            val counts = HashMap<Int, Double>()
            fun add(gram: String, offset: Int) {
                val idx = TextEncoder.hashGram(gram, width.toLong()).toInt() + offset
                counts[idx] = (counts[idx] ?: 0.0) + 1.0
            }

            val allTokens = encoded.split(Regex("""\s+""")).filter { it.isNotEmpty() }
            val words = allTokens.filter { it.codePointCount(0, it.length) >= 2 }
            for (i in words.indices) {
                add(words[i], 0)
                if (i > 0) add("${words[i - 1]} ${words[i]}", 0)
            }
            for (token in allTokens) {
                val padded = " $token "
                val cps = padded.codePoints().toArray()
                for (len in 3..5) {
                    val limit = max(0, cps.size - len)
                    for (i in 0..limit) {
                        val end = minOf(i + len, cps.size)
                        val sub = String(cps, i, end - i)
                        add(sub, width)
                    }
                    if (len >= cps.size) break
                }
            }

            val norms = DoubleArray(2)
            val weighted = HashMap<Int, Double>(counts.size)
            for ((idx, n) in counts) {
                val v = ln1p(n) * idf[idx]
                weighted[idx] = v
                norms[if (idx >= width) 1 else 0] += v * v
            }

            val logits = DoubleArray(3) { c ->
                var acc = bias[c]
                val rowOffset = c * 2 * width
                for ((idx, v) in weighted) {
                    val isChar = idx >= width
                    val norm = sqrt(norms[if (isChar) 1 else 0])
                    val scaled = v * (if (isChar) 0.65 else 1.0) / (if (norm > 0.0) norm else 1.0)
                    acc += scaled * coef[rowOffset + idx]
                }
                acc / temp
            }

            val maxLogit = logits.max()
            var sum = 0.0
            val exps = DoubleArray(3) { i ->
                val e = exp(logits[i] - maxLogit)
                sum += e
                e
            }
            return DoubleArray(3) { i -> exps[i] / sum }
        }
    }
}
