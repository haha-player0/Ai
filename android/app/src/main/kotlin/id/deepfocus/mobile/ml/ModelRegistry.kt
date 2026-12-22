package id.deepfocus.mobile.ml

import android.content.Context
import org.json.JSONObject
import java.io.FileNotFoundException

/**
 * Thread-safe lazy loader for on-device ML classifiers using bundled Android assets.
 */
object ModelRegistry {
    @Volatile
    private var urgencyInstance: UrgencyClassifier? = null

    @Volatile
    private var pageInstance: PageClassifier? = null

    @Volatile
    private var bundleCache: JSONObject? = null

    private fun loadBundle(context: Context): JSONObject {
        bundleCache?.let { return it }
        synchronized(this) {
            bundleCache?.let { return it }
            val text = context.applicationContext.assets.open("attention.json")
                .bufferedReader(Charsets.UTF_8)
                .use { it.readText() }
            return JSONObject(text).also { bundleCache = it }
        }
    }

    fun urgency(context: Context): UrgencyClassifier {
        urgencyInstance?.let { return it }
        synchronized(this) {
            urgencyInstance?.let { return it }
            return UrgencyClassifier(loadBundle(context)).also { urgencyInstance = it }
        }
    }

    fun page(context: Context): PageClassifier {
        pageInstance?.let { return it }
        synchronized(this) {
            pageInstance?.let { return it }
            val bundle = loadBundle(context)
            val pageNet = try {
                val text = context.applicationContext.assets.open("page_net.json")
                    .bufferedReader(Charsets.UTF_8)
                    .use { it.readText() }
                JSONObject(text)
            } catch (_: FileNotFoundException) {
                null
            } catch (_: Exception) {
                null
            }
            return PageClassifier(bundle, pageNet).also { pageInstance = it }
        }
    }
}
