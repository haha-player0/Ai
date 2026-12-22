package id.deepfocus.mobile.ml

import id.deepfocus.mobile.domain.FocusMode
import org.json.JSONObject
import java.net.URI
import java.util.Locale
import kotlin.math.exp
import kotlin.math.ln
import kotlin.math.ln1p
import kotlin.math.max
import kotlin.math.sqrt
import kotlin.math.tanh

data class PageResult(
    val classIndex: Int,
    val label: String,
    val score: Double,
    val usedNeuralModel: Boolean,
    val shouldAlert: Boolean,
    val policyAction: String
)

/**
 * 6-class page relevance classifier mirroring extension/page_net.js + extension/model.js.
 * Uses the calibrated domain prior when training support >= 3 (excluding mixed-use social platforms),
 * otherwise uses the frozen 2-hidden-layer Tanh MLP (page_net.json) with linear fallback.
 */
class PageClassifier(
    bundleRoot: JSONObject,
    pageNetRoot: JSONObject? = null
) {
    private val encoder = TextEncoder.fromBundleJson(bundleRoot)
    private val labels = TextEncoder.jsonArrayToList(
        bundleRoot.getJSONObject("labels").getJSONArray("halaman")
    )
    private val linearSpec = LinearPageModel(bundleRoot.getJSONObject("specs").getJSONObject("halaman"))
    private val neuralSpec = pageNetRoot?.let { TanhPageNet(it) }

    fun classify(
        title: String,
        urlOrHost: String,
        mode: FocusMode = FocusMode.BELAJAR
    ): PageResult {
        val (host, path) = parseHostAndPath(urlOrHost)
        val hasStrongHostPrior = linearSpec.hasStrongPrior(host) &&
            host !in TextEncoder.MIXED_SOCIAL_HOSTS

        val (rawIdx, rawScore, usedNeural) = if (neuralSpec != null && !hasStrongHostPrior) {
            val (i, s) = neuralSpec.predict(encoder, title, host, path)
            Triple(i, s, true)
        } else {
            val (i, s) = linearSpec.predict(encoder, title, host)
            Triple(i, s, false)
        }

        val isHelpSubdomain = host.startsWith("support.") ||
            host.startsWith("help.") ||
            host.startsWith("faq.") ||
            path.lowercase(Locale.ROOT).let { "/help" in it || "/support" in it || "/faq" in it }

        val idx = if (isHelpSubdomain && rawIdx in setOf(2, 3, 4)) 5 else rawIdx
        val score = if (idx != rawIdx) max(rawScore, 0.80) else rawScore

        if (idx < 0) {
            return PageResult(
                classIndex = -1,
                label = "Tidak dikenal",
                score = 0.0,
                usedNeuralModel = false,
                shouldAlert = false,
                policyAction = "Izinkan"
            )
        }

        val alert = when (mode) {
            FocusMode.ISTIRAHAT -> false
            FocusMode.NONTON -> score >= 0.75 && (idx == 3 || idx == 4)
            FocusMode.BELAJAR, FocusMode.RISET -> score >= 0.75 && (idx == 2 || idx == 3 || idx == 4)
        }

        val action = when (mode) {
            FocusMode.ISTIRAHAT -> "Izinkan"
            FocusMode.NONTON -> when (idx) {
                0, 2 -> "Izinkan"
                1, 5 -> "Peringatkan"
                else -> if (alert) "Peringatkan / Blokir" else "Izinkan"
            }
            FocusMode.BELAJAR, FocusMode.RISET -> when (idx) {
                0, 1 -> "Izinkan"
                5 -> "Peringatkan"
                else -> if (alert) "Peringatkan / Blokir" else "Izinkan"
            }
        }

        return PageResult(
            classIndex = idx,
            label = labels.getOrElse(idx) { "Lainnya" },
            score = score,
            usedNeuralModel = usedNeural,
            shouldAlert = alert,
            policyAction = action
        )
    }

    companion object {
        fun parseHostAndPath(raw: String): Pair<String, String> {
            val trimmed = raw.trim()
            if (trimmed.isEmpty()) return "" to ""
            return try {
                val normalized = if ("://" in trimmed) trimmed else "https://$trimmed"
                val uri = URI(normalized)
                val host = (uri.host ?: trimmed.substringBefore("/"))
                    .lowercase(Locale.ROOT)
                    .removePrefix("www.")
                val path = uri.path ?: ""
                host to path
            } catch (_: Exception) {
                val host = trimmed.lowercase(Locale.ROOT)
                    .removePrefix("https://")
                    .removePrefix("http://")
                    .removePrefix("www.")
                    .substringBefore("/")
                val path = if ("/" in trimmed) "/" + trimmed.substringAfter("/") else ""
                host to path
            }
        }
    }

    private class LinearPageModel(spec: JSONObject) {
        val width: Int = spec.getInt("width")
        val idf: DoubleArray = TextEncoder.unpackInt8(spec.getJSONArray("idf"))
        val coef: DoubleArray = TextEncoder.unpackInt8(spec.getJSONArray("coef"))
        val bias: DoubleArray = DoubleArray(6) { spec.getJSONArray("bias").getDouble(it) }
        val temp: Double = spec.getDouble("temp")
        val strength: Double = spec.optDouble("strength", 0.0)
        val intent: Double = spec.optDouble("intent", 0.0)
        val hosts: Map<String, IntArray>

        init {
            val hObj = spec.optJSONObject("hosts")
            val map = HashMap<String, IntArray>()
            if (hObj != null) {
                for (k in hObj.keys()) {
                    val arr = hObj.getJSONArray(k)
                    map[k] = IntArray(arr.length()) { arr.getInt(it) }
                }
            }
            hosts = map
        }

        fun hasStrongPrior(host: String): Boolean {
            val counts = hosts[host] ?: return false
            return counts.sum() >= 3
        }

        fun predict(encoder: TextEncoder, title: String, host: String): Pair<Int, Double> {
            val encoded = encoder.encodeInput(title, host)
            if (encoded.isEmpty()) return -1 to 0.0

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
                        add(String(cps, i, end - i), width)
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

            val logits = DoubleArray(6) { c ->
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

            val maxL = logits.max()
            var total = 0.0
            var z = DoubleArray(6) { i ->
                val e = exp(logits[i] - maxL)
                total += e
                e
            }
            for (i in z.indices) z[i] /= total

            val prior = hosts[host]
            if (prior != null && prior.sum() >= 3 && host !in TextEncoder.MIXED_SOCIAL_HOSTS) {
                val pSum = prior.sum().toDouble()
                z = DoubleArray(6) { i -> (z[i] + strength * prior[i] / pSum) / (1.0 + strength) }
            }
            if (intent > 0.0) {
                val h = TextEncoder.pageHint(encoded)
                if (h >= 0) {
                    z = DoubleArray(6) { i -> (z[i] + (if (i == h) intent else 0.0)) / (1.0 + intent) }
                }
            }

            val best = z.indices.maxBy { z[it] }
            return best to z[best]
        }
    }

    private class TanhPageNet(root: JSONObject) {
        val temperature: Double = root.getDouble("temperature")
        val routes: Set<String> = TextEncoder.jsonArrayToSet(root.getJSONArray("routes"))
        val dicts: List<Map<Long, Int>>
        val idfs: List<DoubleArray>
        val weights: List<DoubleArray>
        val biases: List<DoubleArray>

        init {
            val vocabArr = root.getJSONArray("vocab")
            val dList = mutableListOf<Map<Long, Int>>()
            val iList = mutableListOf<DoubleArray>()
            for (k in 0 until vocabArr.length()) {
                val entry = vocabArr.getJSONArray(k)
                val ids = entry.getJSONArray(0)
                val idf = entry.getJSONArray(1)
                val map = HashMap<Long, Int>(ids.length())
                val idfArr = DoubleArray(idf.length())
                for (i in 0 until ids.length()) {
                    map[ids.getLong(i)] = i
                    idfArr[i] = idf.getDouble(i)
                }
                dList.add(map)
                iList.add(idfArr)
            }
            dicts = dList
            idfs = iList

            val wArr = root.getJSONArray("weights")
            weights = List(wArr.length()) { k -> TextEncoder.unpackInt8(wArr.getJSONArray(k)) }

            val bArr = root.getJSONArray("bias")
            biases = List(bArr.length()) { k ->
                val row = bArr.getJSONArray(k)
                DoubleArray(row.length()) { j -> row.getDouble(j) }
            }
        }

        fun predict(encoder: TextEncoder, title: String, host: String, path: String): Pair<Int, Double> {
            val parts = path.lowercase(Locale.ROOT)
                .split("/")
                .take(5)
                .filter { it in routes }
                .map { "path$it" }
            val encoded = (listOf(encoder.encodeInput(title, host)) + parts)
                .joinToString(" ")
                .trim()
            if (encoded.isEmpty()) return -1 to 0.0

            val tokens = encoded.split(Regex("""\s+""")).filter { it.isNotEmpty() }
            val words = WORD_MIN2.findAll(encoded).map { it.value }.toList()
            val sets = listOf(HashMap<Int, Double>(), HashMap<Int, Double>())

            fun include(k: Int, gram: String) {
                val id = dicts[k][TextEncoder.hashGram(gram, 4294967296L)] ?: return
                sets[k][id] = (sets[k][id] ?: 0.0) + 1.0
            }

            for (i in words.indices) {
                include(0, words[i])
                if (i > 0) include(0, "${words[i - 1]} ${words[i]}")
            }
            for (token in tokens) {
                val padded = " $token "
                val cps = padded.codePoints().toArray()
                for (len in 3..5) {
                    val limit = max(0, cps.size - len)
                    for (i in 0..limit) {
                        val end = minOf(i + len, cps.size)
                        include(1, String(cps, i, end - i))
                    }
                    if (len >= cps.size) break
                }
            }

            // Sparse input vector into layer 0
            val sparseInput = HashMap<Int, Double>()
            var offset = 0
            for (k in sets.indices) {
                val counts = sets[k]
                val idf = idfs[k]
                var norm = 0.0
                val tempVals = HashMap<Int, Double>(counts.size)
                for ((idx, n) in counts) {
                    val v = (1.0 + ln(n)) * idf[idx]
                    tempVals[idx] = v
                    norm += v * v
                }
                val denom = sqrt(norm)
                if (denom > 0.0) {
                    for ((idx, v) in tempVals) {
                        sparseInput[idx + offset] = v / denom
                    }
                }
                offset += idf.size
            }

            // Layer 0 (sparse -> dense)
            val b0 = biases[0].copyOf()
            val w0 = weights[0]
            val out0 = b0.size
            for ((i, v) in sparseInput) {
                val row = i * out0
                for (j in 0 until out0) {
                    b0[j] += v * w0[row + j]
                }
            }
            var act = DoubleArray(out0) { tanh(b0[it]) }

            // Remaining dense layers
            for (k in 1 until weights.size) {
                val b = biases[k].copyOf()
                val w = weights[k]
                val outDim = b.size
                for (i in act.indices) {
                    val v = act[i]
                    val row = i * outDim
                    for (j in 0 until outDim) {
                        b[j] += v * w[row + j]
                    }
                }
                act = if (k < weights.size - 1) {
                    DoubleArray(outDim) { tanh(b[it]) }
                } else {
                    b
                }
            }

            val best = act.indices.maxBy { act[it] }
            var denom = 0.0
            for (v in act) {
                denom += exp((v - act[best]) / temperature)
            }
            return best to (1.0 / denom)
        }

        companion object {
            private val WORD_MIN2 = Regex("""[\p{L}\p{N}_]{2,}""")
        }
    }
}
