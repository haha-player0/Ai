package id.deepfocus.mobile.ml

import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.EOFException
import java.io.IOException
import java.nio.charset.StandardCharsets
import java.util.Base64
import java.util.Locale
import java.util.TreeSet
import java.util.zip.InflaterInputStream
import kotlin.math.abs

/**
 * Portable text preprocessing, MurmurHash3 n-gram hashing, and int8 weight unpacking.
 * Mirrors extension/model.js and extension/page_net.js without Android framework dependencies
 * so it runs identically on Android (API 28+) and JVM unit tests.
 */
class TextEncoder(
    private val baseMap: Map<String, String>,
    private val groups: Map<String, List<String>>,
    private val stopWords: Set<String>,
    val englishWords: Set<String>
) {
    fun encodeInput(rawText: String, host: String = ""): String {
        val cleaned = rawText
            .lowercase(Locale.ROOT)
            .replace(URL_REGEX, " tautan ")
            .replace(TIME_REGEX, " penandajam ")
            .replace(NUM_REGEX, " angka ")

        val mapped = WORD_REGEX.findAll(cleaned)
            .map { m ->
                val w = m.value
                baseMap[w] ?: w
            }
            .toList()

        val joined = mapped.joinToString(" ").replace("hari ini", "hariini")
        val bodyTokens = joined.split(" ").filter { it.isNotEmpty() && it !in stopWords }
        val body = bodyTokens.joinToString(" ")
        val bodyTokenSet = bodyTokens.toSet()

        val tags = TreeSet<String>()
        for ((key, groupWords) in groups) {
            if (groupWords.any { it in bodyTokenSet }) {
                tags.add(key)
            }
        }

        if (NEGATED_URGENT_REGEX.containsMatchIn(body)) {
            tags.remove("critical")
            tags.add("later")
        }
        if (IMMINENT_REGEX.containsMatchIn(body)) {
            tags.add("critical")
        }
        if ("campaign" in tags) {
            tags.remove("critical")
        }

        val cues = tags.joinToString(" ") { "cue$it" }
        val hostPart = host
            .lowercase(Locale.ROOT)
            .split(".")
            .filter { it.isNotEmpty() && it !in HOST_STOP }
            .joinToString(" ")

        return listOf(body, cues, cues, hostPart)
            .joinToString(" ")
            .trim()
            .replace(MULTI_SPACE, " ")
    }

    companion object {
        private val URL_REGEX = Regex(
            """https?://\S+|www\.\S+|\S+@\S+|@[\w.]+|\b[\w.-]+\.(?:com|id|net|org|io|co|edu)(?:/\S*)?"""
        )
        private val TIME_REGEX = Regex("""\b(?:[01]?\d|2[0-3])[:.]\d{2}\b""")
        private val NUM_REGEX = Regex("""\+?\d[\d -]{5,}\d|\d+""")
        val WORD_REGEX = Regex("""[\p{L}\p{N}_]+""")
        private val MULTI_SPACE = Regex("""\s+""")
        private val HOST_STOP = setOf("id", "co", "org", "net", "com", "www", "app", "io")
        val MIXED_SOCIAL_HOSTS = setOf("youtube.com", "facebook.com", "instagram.com", "tiktok.com")

        val NEGATED_URGENT_REGEX = Regex(
            """\b(tidak|bukan|belum|jangan|ga|nggak|gak) (terlalu )?(urgent|mendesak|darurat|keadaan darurat|perlu buru|usah buru)\b|\bno rush\b|\bnot urgent\b|\bnanti aja\b|\bkalau longgar\b"""
        )
        val HYPOTHETICAL_REGEX = Regex(
            """\b(simulasi|latihan|risiko|pencegahan|sosialisasi|materi|bukan keadaan darurat|tidak mendesak)\b"""
        )
        private val IMMINENT_REGEX = Regex(
            """\b(angka (menit|detik|mnt|menitlagi)|sebentar lagi|last call|bentar lagi)\b"""
        )

        /**
         * Tier-1 unconditional safety override (medical emergencies, account security/OTP, active financial risk).
         * Ignored only when explicitly hypothetical/negated (e.g. "risiko kebakaran saat sosialisasi").
         */
        val CRITICAL_SAFETY_REGEX = Regex(
            """\b(ambulans|pingsan|sesak|terjebak|pendarahan|kecelakaan|terluka|igd|kritis|kebakaran|bahaya|dibajak|otp|verifikasi|password|sandi|pin|penipuan|fraud|refund|transaksi|pembayaran|transfer|rekening|keamanan|login|terkunci)\b"""
        )

        /**
         * Tier-2 context-sensitive urgency keywords.
         * Suppressed when negated ("tidak mendesak") or inside a promotional campaign ("promo berakhir 5 menit lagi").
         */
        val SOFT_URGENCY_REGEX = Regex(
            """\b(urgent|asap|emergency|darurat|mendesak|segera|sekarang|menit|minutes?|detik|panggilan|telepon|rapat|ujian|sidang|deadline|kurir|driver|pesanan|paket|delivery|cancelled|rumah sakit)\b"""
        )

        val PROMO_REGEX = Regex(
            """\b(diskon|promo|promosi|flash sale|hot deals?|voucher|cashback|gratis ongkir|discount|kupon|obral|tukar miles|bonus koin|beli dua|stok habis|paket data termurah)\b"""
        )

        private val INCIDENT_MEDICAL = Regex(
            """\b(ambulans|pingsan|sesak|terjebak|pendarahan|kecelakaan|dibajak|igd|petugas medis|kritis|terluka)\b"""
        )
        private val INCIDENT_ACCOUNT_TARGET = Regex(
            """\b(akun|password|sandi|rekening|kartu|transaksi|penarikan)\b"""
        )
        private val INCIDENT_ACCOUNT_RISK = Regex(
            """\b(tidak (saya |aku )?(kenali?|lakukan|minta)|mencurigakan|diganti orang|tanpa izin)\b"""
        )
        private val INCIDENT_COURIER = Regex("""\b(kurir|driver|pengemudi|ojek)\b""")
        private val INCIDENT_COURIER_STATUS = Regex(
            """\b(salah alamat|salah lokasi|tidak ketemu|menunggu|sudah sampai|sudah tiba)\b"""
        )
        private val INCIDENT_SOON = Regex(
            """\b(angka|satu|dua|tiga|empat|lima|sepuluh|one|two|three|five|ten) (menit|mnt|minutes?|detik|seconds?)\b"""
        )
        private val INCIDENT_EVENT_SOON = Regex(
            """\b(berangkat|mulai|dimulai|batal|gantiin|start|starts|leaves|tutup|kumpul|ditutup|deadline)\b"""
        )
        private val INCIDENT_SCHEDULE = Regex("""\b(ujian|sidang|kelas|rapat|wawancara)\b""")
        private val INCIDENT_SCHEDULE_CHANGE = Regex("""\b(dimajukan|pindah|dipindahkan|dibatalkan)\b""")
        private val INCIDENT_SCHEDULE_NOW = Regex("""\b(sekarang|langsung|segera|sudah|udah|menit)\b""")

        private val HINT_PATTERNS = listOf(
            Regex("""\b(cueacademic|learn|beginners?|courses?|lesson|lectures?|textbooks?|syllabus|oer)\b"""),
            Regex("""\b(cueoffice|workflows?|kanban|tasks?|workspaces?)\b"""),
            Regex("""\b(cuemedia|streaming|episodes?|trailers?)\b"""),
            Regex("""\b(cuefeed|retweet|pinboard|tweets?|newsfeed)\b"""),
            Regex("""\b(cuestore|checkout|shopping|shop|cart|buy)\b"""),
            Regex("""\b(cueutility|faq|support|bantuan)\b""")
        )
        private val HELP_CENTER_REGEX = Regex("""\b(faq|help center|support|pusat bantuan)\b""")

        fun fromBundleJson(root: JSONObject): TextEncoder {
            val baseObj = root.getJSONObject("base")
            val baseMap = HashMap<String, String>(baseObj.length())
            for (k in baseObj.keys()) {
                baseMap[k] = baseObj.getString(k)
            }

            val groupsObj = root.getJSONObject("groups")
            val groups = HashMap<String, List<String>>(groupsObj.length())
            for (k in groupsObj.keys()) {
                groups[k] = groupsObj.getString(k).split(" ").filter { it.isNotEmpty() }
            }

            val stop = jsonArrayToSet(root.getJSONArray("stop"))
            val en = jsonArrayToSet(root.getJSONArray("en"))
            return TextEncoder(baseMap, groups, stop, en)
        }

        fun jsonArrayToSet(arr: JSONArray): Set<String> {
            val out = HashSet<String>(arr.length())
            for (i in 0 until arr.length()) {
                out.add(arr.getString(i))
            }
            return out
        }

        fun jsonArrayToList(arr: JSONArray): List<String> {
            val out = ArrayList<String>(arr.length())
            for (i in 0 until arr.length()) {
                out.add(arr.getString(i))
            }
            return out
        }

        /**
         * Matches extension/model.js indexOfGram(token, width).
         * Supports both standard width (e.g. 2048) and 2^32 (4294967296L) used by page_net.js.
         */
        fun hashGram(token: String, width: Long): Long {
            val bytes = token.toByteArray(StandardCharsets.UTF_8)
            val n = bytes.size
            var h = 0
            var i = 0
            while (i < n) {
                var k = 0
                var j = 0
                while (j < 4 && i + j < n) {
                    k = k or ((bytes[i + j].toInt() and 0xFF) shl (8 * j))
                    j++
                }
                k *= 0xcc9e2d51.toInt()
                k = Integer.rotateLeft(k, 15) * 0x1b873593
                h = h xor k
                if (i + 3 < n) {
                    h = Integer.rotateLeft(h, 13) * 5 + 0xe6546b64.toInt()
                }
                i += 4
            }
            h = h xor n
            h = (h xor (h ushr 16)) * 0x85ebca6b.toInt()
            h = (h xor (h ushr 13)) * 0xc2b2ae35.toInt()
            val signedFinal = h xor (h ushr 16)
            return abs(signedFinal.toLong()) % width
        }

        fun unpackInt8(spec: JSONArray): DoubleArray {
            val shape = spec.getJSONArray(0)
            var size = 1
            for (i in 0 until shape.length()) {
                size *= shape.getInt(i)
            }
            val scale = spec.getDouble(1)
            val rawBytes = Base64.getDecoder().decode(spec.getString(2))
            val out = DoubleArray(size)
            InflaterInputStream(ByteArrayInputStream(rawBytes)).use { zin ->
                for (i in 0 until size) {
                    val b = zin.read()
                    if (b < 0) throw EOFException("Unexpected end of weight stream at $i/$size")
                    out[i] = b.toByte().toDouble() * scale
                }
                if (zin.read() != -1) {
                    throw IOException("Trailing bytes in weight stream")
                }
            }
            return out
        }

        fun isNegatedOrHypothetical(rawLower: String): Boolean =
            NEGATED_URGENT_REGEX.containsMatchIn(rawLower) || HYPOTHETICAL_REGEX.containsMatchIn(rawLower)

        fun isIncident(encoded: String): Boolean {
            if (HYPOTHETICAL_REGEX.containsMatchIn(encoded)) return false
            if (INCIDENT_MEDICAL.containsMatchIn(encoded)) return true
            if (INCIDENT_ACCOUNT_TARGET.containsMatchIn(encoded) &&
                INCIDENT_ACCOUNT_RISK.containsMatchIn(encoded)
            ) return true
            if ("cuecampaign" in encoded) return false
            if (INCIDENT_COURIER.containsMatchIn(encoded) &&
                INCIDENT_COURIER_STATUS.containsMatchIn(encoded)
            ) return true
            if (INCIDENT_SOON.containsMatchIn(encoded) &&
                INCIDENT_EVENT_SOON.containsMatchIn(encoded)
            ) return true
            return INCIDENT_SCHEDULE.containsMatchIn(encoded) &&
                INCIDENT_SCHEDULE_CHANGE.containsMatchIn(encoded) &&
                INCIDENT_SCHEDULE_NOW.containsMatchIn(encoded)
        }

        fun pageHint(encoded: String): Int {
            val hits = mutableListOf<Int>()
            HINT_PATTERNS.forEachIndexed { index, regex ->
                if (regex.containsMatchIn(encoded)) hits.add(index)
            }
            if (5 in hits && HELP_CENTER_REGEX.containsMatchIn(encoded)) return 5
            return if (hits.size == 1) hits[0] else -1
        }
    }
}
