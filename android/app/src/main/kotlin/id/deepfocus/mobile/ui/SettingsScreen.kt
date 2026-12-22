package id.deepfocus.mobile.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import id.deepfocus.mobile.ui.theme.AlertRed
import id.deepfocus.mobile.ui.theme.DeepGreen
import id.deepfocus.mobile.ui.theme.DeepInk
import id.deepfocus.mobile.ui.theme.FogBg
import id.deepfocus.mobile.ui.theme.MutedTeal

data class SettingsState(
    val watchEnabled: Boolean,
    val restrictEnabled: Boolean,
    val browserWatchEnabled: Boolean,
    val whatsappGateEnabled: Boolean,
    val whatsappSnoozeEnabled: Boolean,
    val priorityContacts: String,
    val inboxEnabled: Boolean,
    val snoozeEnabled: Boolean,
    val youtube: Boolean,
    val instagram: Boolean,
    val facebook: Boolean,
    val tiktok: Boolean,
    val watchLive: Boolean,
    val inboxLive: Boolean
)

@Composable
fun SettingsScreen(
    state: SettingsState,
    onTogglePref: (key: String, value: Boolean) -> Unit,
    onPriorityContactsChange: (String) -> Unit,
    onOpenAccessibilitySettings: () -> Unit,
    onOpenNotificationSettings: () -> Unit,
    onClearAllData: () -> Unit
) {
    val scroll = rememberScrollState()
    var showAccessDialog by remember { mutableStateOf(false) }
    var showNotifyDialog by remember { mutableStateOf(false) }
    var showResetDialog by remember { mutableStateOf(false) }
    var contactsDraft by remember(state.priorityContacts) { mutableStateOf(state.priorityContacts) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(FogBg)
            .verticalScroll(scroll)
            .padding(horizontal = 18.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text(
            text = "Pengaturan & Izin",
            fontSize = 22.sp,
            fontWeight = FontWeight.Bold,
            color = DeepInk
        )

        // WhatsApp Message Gate Card (Primary communication channel)
        Card(
            colors = CardDefaults.cardColors(containerColor = Color.White),
            shape = RoundedCornerShape(20.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = "Gerbang Pesan WhatsApp",
                    fontSize = 17.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                Text(
                    text = "Mendukung WhatsApp & WhatsApp Business. Panggilan, OTP, kondisi darurat, dan kontak prioritas selalu lolos seketika.",
                    fontSize = 13.sp,
                    color = MutedTeal
                )
                ToggleRow(
                    title = "Klasifikasi pesan WhatsApp otomatis",
                    subtitle = "Menilai urgensi pesan masuk secara lokal ke Digest sesi",
                    checked = state.whatsappGateEnabled,
                    onCheckedChange = { onTogglePref("whatsapp_gate", it) }
                )
                ToggleRow(
                    title = "Tunda pesan WA tidak mendesak",
                    subtitle = "Menunda notifikasi Penting–tunda & Tidak penting hingga 5 menit saat fokus",
                    checked = state.whatsappSnoozeEnabled,
                    onCheckedChange = { onTogglePref("whatsapp_snooze", it) }
                )
                OutlinedTextField(
                    value = contactsDraft,
                    onValueChange = {
                        contactsDraft = it
                        onPriorityContactsChange(it)
                    },
                    label = { Text("Kontak / Grup Prioritas WhatsApp") },
                    placeholder = { Text("Pisahkan koma, mis: Ibu, Ayah, Dosen, Grup Skripsi") },
                    singleLine = false,
                    maxLines = 3,
                    modifier = Modifier.fillMaxWidth()
                )
                Button(
                    onClick = { showNotifyDialog = true },
                    colors = ButtonDefaults.buttonColors(containerColor = DeepGreen),
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        if (state.inboxLive) "Akses notifikasi terhubung ›" else "Izinkan akses notifikasi ›",
                        fontWeight = FontWeight.SemiBold
                    )
                }
            }
        }

        // Short-form video monitoring card
        Card(
            colors = CardDefaults.cardColors(containerColor = Color.White),
            shape = RoundedCornerShape(20.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = "Pemantauan Video Pendek & Browser",
                    fontSize = 17.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                ToggleRow(
                    title = "Pantau video pendek",
                    subtitle = "Peringatan pada perpindahan ke-4 (lintas feed pendek)",
                    checked = state.watchEnabled,
                    onCheckedChange = { onTogglePref("watch", it) }
                )
                ToggleRow(
                    title = "Jeda feed setelah 6 perpindahan",
                    subtitle = "Overlay 2 menit (bisa dibatalkan kapan saja)",
                    checked = state.restrictEnabled,
                    onCheckedChange = { onTogglePref("restrict", it) }
                )
                ToggleRow(
                    title = "Ingatkan halaman di browser mobile",
                    subtitle = "Opsional: nilai domain Chrome/Edge/Brave/Firefox secara lokal",
                    checked = state.browserWatchEnabled,
                    onCheckedChange = { onTogglePref("browser_watch", it) }
                )

                HorizontalDivider(color = Color(0xFFE7F0EC))
                Text(
                    text = "Aplikasi yang dipantau",
                    fontSize = 14.sp,
                    fontWeight = FontWeight.SemiBold,
                    color = DeepInk
                )
                AppCheckRow("YouTube Shorts", state.youtube) { onTogglePref("youtube", it) }
                AppCheckRow("Instagram Reels", state.instagram) { onTogglePref("instagram", it) }
                AppCheckRow("Facebook Reels", state.facebook) { onTogglePref("facebook", it) }
                AppCheckRow("TikTok For You", state.tiktok) { onTogglePref("tiktok", it) }

                Button(
                    onClick = { showAccessDialog = true },
                    colors = ButtonDefaults.buttonColors(containerColor = DeepGreen),
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        if (state.watchLive) "Aksesibilitas terhubung ›" else "Izinkan aksesibilitas ›",
                        fontWeight = FontWeight.SemiBold
                    )
                }
            }
        }

        // Other Notifications & Promo card
        Card(
            colors = CardDefaults.cardColors(containerColor = Color.White),
            shape = RoundedCornerShape(20.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = "Notifikasi Aplikasi Lain & Promo",
                    fontSize = 17.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                ToggleRow(
                    title = "Nilai urgensi notifikasi lain",
                    subtitle = "Klasifikasi lokal untuk aplikasi selain WhatsApp",
                    checked = state.inboxEnabled,
                    onCheckedChange = { onTogglePref("inbox", it) }
                )
                ToggleRow(
                    title = "Tunda promo e-commerce",
                    subtitle = "Hanya promo berisiko rendah dari Shopee, Tokopedia, Lazada (maks. 5 menit)",
                    checked = state.snoozeEnabled,
                    onCheckedChange = { onTogglePref("snooze", it) }
                )
            }
        }

        // Privacy & Reset card
        Card(
            colors = CardDefaults.cardColors(containerColor = Color.White),
            shape = RoundedCornerShape(20.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = "Privasi & Data Lokal",
                    fontSize = 17.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                Text(
                    text = "DeepFocus tidak memiliki izin INTERNET dan tidak mencadangkan data. Hanya pengaturan, timer, dan hitungan ringkasan yang tersimpan lokal. Cabut izin kapan saja lewat Pengaturan Android.",
                    fontSize = 13.sp,
                    color = MutedTeal
                )
                OutlinedButton(
                    onClick = { showResetDialog = true },
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = AlertRed),
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Hapus data lokal & reset sesi", fontWeight = FontWeight.SemiBold)
                }
            }
        }
    }

    if (showAccessDialog) {
        AlertDialog(
            onDismissRequest = { showAccessDialog = false },
            title = { Text("Izin Aksesibilitas") },
            text = {
                Text(
                    "Aksesibilitas memungkinkan DeepFocus memeriksa penanda feed dan perpindahan scroll di aplikasi video pendek yang dipilih saat sesi fokus aktif. Tidak ada konten layar yang disimpan atau dikirim."
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    showAccessDialog = false
                    onOpenAccessibilitySettings()
                }) { Text("Buka Pengaturan") }
            },
            dismissButton = {
                TextButton(onClick = { showAccessDialog = false }) { Text("Batal") }
            }
        )
    }

    if (showNotifyDialog) {
        AlertDialog(
            onDismissRequest = { showNotifyDialog = false },
            title = { Text("Izin Akses Notifikasi") },
            text = {
                Text(
                    "Akses notifikasi memungkinkan penilaian urgensi lokal saat sesi fokus aktif. Panggilan, alarm, dan pesan mendesak selalu dilewatkan. Penundaan promo bersifat opsional dan dapat dinonaktifkan kapan saja."
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    showNotifyDialog = false
                    onOpenNotificationSettings()
                }) { Text("Buka Pengaturan") }
            },
            dismissButton = {
                TextButton(onClick = { showNotifyDialog = false }) { Text("Batal") }
            }
        )
    }

    if (showResetDialog) {
        AlertDialog(
            onDismissRequest = { showResetDialog = false },
            title = { Text("Hapus data dan akhiri fokus?") },
            text = {
                Text("Pengaturan, ringkasan hitungan, dan digest sesi akan dihapus. Notifikasi yang sudah ditunda mengikuti timer Android.")
            },
            confirmButton = {
                TextButton(onClick = {
                    showResetDialog = false
                    onClearAllData()
                }) { Text("Hapus", color = AlertRed) }
            },
            dismissButton = {
                TextButton(onClick = { showResetDialog = false }) { Text("Batal") }
            }
        )
    }
}

@Composable
private fun ToggleRow(
    title: String,
    subtitle: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(modifier = Modifier.weight(1f).padding(end = 12.dp)) {
            Text(text = title, fontSize = 15.sp, fontWeight = FontWeight.Medium, color = DeepInk)
            Text(text = subtitle, fontSize = 12.sp, color = MutedTeal)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}

@Composable
private fun AppCheckRow(label: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.fillMaxWidth()
    ) {
        Checkbox(checked = checked, onCheckedChange = onCheckedChange)
        Text(text = label, fontSize = 14.sp, color = DeepInk)
    }
}
