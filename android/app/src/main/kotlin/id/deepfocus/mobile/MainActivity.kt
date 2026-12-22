package id.deepfocus.mobile

import android.content.ActivityNotFoundException
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.FactCheck
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Timer
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import id.deepfocus.mobile.domain.FocusStore
import id.deepfocus.mobile.domain.SessionDigest
import id.deepfocus.mobile.ml.ModelRegistry
import id.deepfocus.mobile.service.FeedWatchService
import id.deepfocus.mobile.service.NotificationGateService
import id.deepfocus.mobile.ui.CheckerScreen
import id.deepfocus.mobile.ui.FocusScreen
import id.deepfocus.mobile.ui.SettingsScreen
import id.deepfocus.mobile.ui.SettingsState
import id.deepfocus.mobile.ui.theme.DeepFocusTheme
import kotlinx.coroutines.delay

class MainActivity : ComponentActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            DeepFocusTheme {
                DeepFocusApp()
            }
        }
    }

    private fun openSystemSettings(action: String) {
        try {
            startActivity(Intent(action))
        } catch (_: ActivityNotFoundException) {
            startActivity(Intent(Settings.ACTION_SETTINGS))
        }
    }

    @Composable
    private fun DeepFocusApp() {
        var selectedTab by remember { mutableIntStateOf(0) }
        var tickVersion by remember { mutableIntStateOf(0) }

        LaunchedEffect(Unit) {
            while (true) {
                delay(1000L)
                tickVersion++
            }
        }

        // Recompute live state on every tick or user mutation
        val snapshot = remember(tickVersion) { FocusStore.snapshot(this) }
        val prefs = remember { FocusStore.prefs(this) }
        val settingsState = remember(tickVersion) {
            SettingsState(
                watchEnabled = prefs.getBoolean("watch", true),
                restrictEnabled = prefs.getBoolean("restrict", true),
                browserWatchEnabled = prefs.getBoolean("browser_watch", false),
                whatsappGateEnabled = prefs.getBoolean("whatsapp_gate", true),
                whatsappSnoozeEnabled = prefs.getBoolean("whatsapp_snooze", false),
                priorityContacts = FocusStore.priorityContacts(this),
                inboxEnabled = prefs.getBoolean("inbox", true),
                snoozeEnabled = prefs.getBoolean("snooze", false),
                youtube = prefs.getBoolean("youtube", true),
                instagram = prefs.getBoolean("instagram", true),
                facebook = prefs.getBoolean("facebook", true),
                tiktok = prefs.getBoolean("tiktok", true),
                watchLive = FeedWatchService.live,
                inboxLive = NotificationGateService.live
            )
        }
        val digestItems = remember(tickVersion) { SessionDigest.snapshot() }

        Scaffold(
            bottomBar = {
                NavigationBar(containerColor = Color.White) {
                    NavigationBarItem(
                        selected = selectedTab == 0,
                        onClick = { selectedTab = 0 },
                        icon = { Icon(Icons.Default.Timer, contentDescription = "Fokus") },
                        label = { Text("Fokus") }
                    )
                    NavigationBarItem(
                        selected = selectedTab == 1,
                        onClick = { selectedTab = 1 },
                        icon = { Icon(Icons.AutoMirrored.Filled.FactCheck, contentDescription = "Periksa") },
                        label = { Text("Periksa") }
                    )
                    NavigationBarItem(
                        selected = selectedTab == 2,
                        onClick = { selectedTab = 2 },
                        icon = { Icon(Icons.Default.Settings, contentDescription = "Pengaturan") },
                        label = { Text("Pengaturan") }
                    )
                }
            }
        ) { innerPadding ->
            Box(modifier = Modifier.padding(innerPadding)) {
                val notifyReady = (settingsState.whatsappGateEnabled || settingsState.inboxEnabled) && settingsState.inboxLive
                when (selectedTab) {
                    0 -> FocusScreen(
                        snapshot = snapshot,
                        watchReady = settingsState.watchEnabled && settingsState.watchLive,
                        inboxReady = notifyReady,
                        sensorDiagnostic = FeedWatchService.lastDiagnostic,
                        onStartOrStop = {
                            if (snapshot.isActive) {
                                FocusStore.stopSession(this@MainActivity)
                            } else {
                                FocusStore.startSession(this@MainActivity)
                                if (!(settingsState.watchEnabled && settingsState.watchLive) && !notifyReady) {
                                    Toast.makeText(
                                        this@MainActivity,
                                        "Timer dimulai. Aktifkan layanan di Pengaturan untuk pemantauan otomatis.",
                                        Toast.LENGTH_LONG
                                    ).show()
                                }
                            }
                            tickVersion++
                        },
                        onToggleBreak = {
                            FocusStore.toggleBreak(this@MainActivity)
                            tickVersion++
                        },
                        onSelectMode = { mode ->
                            FocusStore.setMode(this@MainActivity, mode)
                            tickVersion++
                        },
                        onSelectMinutes = { min ->
                            FocusStore.setConfiguredMinutes(this@MainActivity, min)
                            tickVersion++
                        },
                        onOpenSettingsTab = { selectedTab = 2 }
                    )

                    1 -> CheckerScreen(
                        activeMode = snapshot.mode,
                        isOnBreak = snapshot.isOnBreak,
                        digestItems = digestItems,
                        onClassifyMessage = { text, priority ->
                            ModelRegistry.urgency(this@MainActivity)
                                .classifyManual(text, priority, snapshot.isOnBreak)
                        },
                        onClassifyPage = { title, url ->
                            ModelRegistry.page(this@MainActivity)
                                .classify(title, url, snapshot.mode)
                        },
                        onClearDigest = {
                            SessionDigest.clear()
                            tickVersion++
                        }
                    )

                    2 -> SettingsScreen(
                        state = settingsState,
                        onTogglePref = { key, value ->
                            prefs.edit().putBoolean(key, value).apply()
                            if (!value && (key == "watch" || key == "restrict")) {
                                FocusStore.resetStreak(this@MainActivity)
                                FocusStore.clearLock(this@MainActivity, countAsOverride = false)
                            }
                            if (key in setOf("youtube", "instagram", "facebook", "tiktok")) {
                                FocusStore.resetStreak(this@MainActivity)
                            }
                            tickVersion++
                        },
                        onPriorityContactsChange = { contacts ->
                            FocusStore.setPriorityContacts(this@MainActivity, contacts)
                            tickVersion++
                        },
                        onOpenAccessibilitySettings = {
                            openSystemSettings(Settings.ACTION_ACCESSIBILITY_SETTINGS)
                        },
                        onOpenNotificationSettings = {
                            openSystemSettings(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)
                        },
                        onClearAllData = {
                            FocusStore.clearAllLocalData(this@MainActivity)
                            tickVersion++
                        }
                    )
                }
            }
        }
    }
}
