package id.deepfocus.mobile.domain

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import id.deepfocus.mobile.MainActivity
import id.deepfocus.mobile.R

/**
 * Displays a low-priority silent ongoing status notification while a focus session is active.
 * Gracefully no-ops on Android 13+ if POST_NOTIFICATIONS has not been granted.
 */
object FocusNotifier {
    private const val CHANNEL_ID = "deepfocus_session"
    private const val NOTIF_ID = 4201

    fun showActive(context: Context, mode: FocusMode, minutes: Int) {
        if (Build.VERSION.SDK_INT >= 33 &&
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            return
        }
        try {
            val nm = context.getSystemService(NotificationManager::class.java) ?: return
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Status Sesi Fokus",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Menampilkan status sesi fokus DeepFocus yang sedang berjalan"
                setShowBadge(false)
            }
            nm.createNotificationChannel(channel)

            val launchIntent = Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            }
            val pi = PendingIntent.getActivity(
                context,
                0,
                launchIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )

            val notif = Notification.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.mark)
                .setContentTitle("DeepFocus aktif · ${mode.displayName}")
                .setContentText("Sesi fokus $minutes menit sedang berjalan secara lokal.")
                .setOngoing(true)
                .setContentIntent(pi)
                .build()

            nm.notify(NOTIF_ID, notif)
        } catch (_: Exception) {
        }
    }

    fun cancel(context: Context) {
        try {
            context.getSystemService(NotificationManager::class.java)?.cancel(NOTIF_ID)
        } catch (_: Exception) {
        }
    }
}
