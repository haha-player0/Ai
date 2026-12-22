package id.deepfocus.mobile.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import id.deepfocus.mobile.domain.FocusMode
import id.deepfocus.mobile.domain.FocusSnapshot
import id.deepfocus.mobile.ui.theme.DeepGreen
import id.deepfocus.mobile.ui.theme.DeepInk
import id.deepfocus.mobile.ui.theme.FogBg
import id.deepfocus.mobile.ui.theme.MintAccent
import id.deepfocus.mobile.ui.theme.MutedTeal
import id.deepfocus.mobile.ui.theme.SoftMint
import java.util.Locale
import kotlin.math.roundToInt

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun FocusScreen(
    snapshot: FocusSnapshot,
    watchReady: Boolean,
    inboxReady: Boolean,
    sensorDiagnostic: String,
    onStartOrStop: () -> Unit,
    onToggleBreak: () -> Unit,
    onSelectMode: (FocusMode) -> Unit,
    onSelectMinutes: (Int) -> Unit,
    onOpenSettingsTab: () -> Unit
) {
    val scroll = rememberScrollState()
    val totalSeconds = if (snapshot.isActive) {
        (snapshot.remainingMillis + 999L) / 1000L
    } else {
        snapshot.configuredMinutes * 60L
    }
    val clockText = String.format(Locale.ROOT, "%02d:%02d", totalSeconds / 60L, totalSeconds % 60L)

    val statusText = when {
        !snapshot.isActive -> "Siap untuk fokus · ${snapshot.mode.displayName}"
        snapshot.isOnBreak -> {
            val bSec = (snapshot.breakRemainingMillis + 999L) / 1000L
            "Istirahat ${bSec / 60}:${String.format(Locale.ROOT, "%02d", bSec % 60)} · timer tetap berjalan"
        }
        snapshot.lockRemainingMillis > 0L -> {
            val lSec = (snapshot.lockRemainingMillis + 999L) / 1000L
            "Jeda feed aktif · $lSec detik"
        }
        !watchReady && !inboxReady -> "Layanan belum terhubung"
        else -> "Fokus aktif · ${snapshot.mode.displayName}"
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(FogBg)
            .verticalScroll(scroll)
            .padding(horizontal = 18.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text(
                    text = "◉ DeepFocus",
                    fontSize = 24.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                Text(
                    text = "Penjaga fokus lokal • Tanpa internet",
                    fontSize = 13.sp,
                    color = MutedTeal
                )
            }
            Surface(
                color = SoftMint,
                shape = RoundedCornerShape(20.dp)
            ) {
                Text(
                    text = "Di perangkat",
                    color = DeepGreen,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp)
                )
            }
        }

        // Hero Session Card
        Card(
            colors = CardDefaults.cardColors(containerColor = DeepInk),
            shape = RoundedCornerShape(24.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(22.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = statusText,
                    color = MintAccent,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = clockText,
                    color = Color.White,
                    fontSize = 52.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 1.sp
                )
                Row(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    StatusPill(
                        label = if (watchReady) "Video: Siap" else "Video: Nonaktif",
                        active = watchReady
                    )
                    StatusPill(
                        label = if (inboxReady) "Notifikasi: Siap" else "Notifikasi: Nonaktif",
                        active = inboxReady
                    )
                }

                if (snapshot.isActive && !snapshot.isOnBreak && watchReady) {
                    Text(
                        text = "Perpindahan beruntun: ${snapshot.runStreak} / 6 · Sensor: $sensorDiagnostic",
                        color = Color(0xFFD6ECE5),
                        fontSize = 13.sp
                    )
                } else if (watchReady) {
                    Text(
                        text = "Sensor: $sensorDiagnostic",
                        color = Color(0xFFB5D6CD),
                        fontSize = 12.sp
                    )
                }

                Spacer(Modifier.height(4.dp))

                Button(
                    onClick = onStartOrStop,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (snapshot.isActive) Color(0xFFE1EEE6) else MintAccent,
                        contentColor = DeepInk
                    ),
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(50.dp)
                ) {
                    Text(
                        text = if (snapshot.isActive) "Akhiri fokus" else "Mulai fokus",
                        fontSize = 16.sp,
                        fontWeight = FontWeight.Bold
                    )
                }

                if (snapshot.isActive) {
                    val canStartBreak = snapshot.isOnBreak || snapshot.breakRemainingMillis >= 1000L
                    OutlinedButton(
                        onClick = onToggleBreak,
                        enabled = canStartBreak,
                        colors = ButtonDefaults.outlinedButtonColors(
                            contentColor = Color.White
                        ),
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(46.dp)
                    ) {
                        val breakLabel = when {
                            snapshot.isOnBreak -> "Lanjut fokus lebih awal"
                            canStartBreak -> "Istirahat (${(snapshot.breakRemainingMillis + 59_999L) / 60_000L} menit tersisa)"
                            else -> "Anggaran istirahat habis"
                        }
                        Text(breakLabel, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
        }

        if (!watchReady && !inboxReady) {
            Card(
                colors = CardDefaults.cardColors(containerColor = Color(0xFFFFF7ED)),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Text(
                        text = "Aktifkan minimal satu layanan untuk pemantauan otomatis",
                        fontWeight = FontWeight.Bold,
                        color = Color(0xFF9A3412),
                        fontSize = 14.sp
                    )
                    Text(
                        text = "Buka tab Pengaturan untuk mengizinkan Aksesibilitas (video pendek) atau Akses Notifikasi. Pemeriksa manual di tab Periksa tetap bisa digunakan kapan saja.",
                        color = Color(0xFF7C2D12),
                        fontSize = 13.sp
                    )
                    OutlinedButton(
                        onClick = onOpenSettingsTab,
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text("Buka Pengaturan Izin")
                    }
                }
            }
        }

        // Mode & Duration configuration (editable when idle)
        if (!snapshot.isActive) {
            Card(
                colors = CardDefaults.cardColors(containerColor = Color.White),
                shape = RoundedCornerShape(20.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Text(
                        text = "Aktivitas & Durasi",
                        fontSize = 17.sp,
                        fontWeight = FontWeight.Bold,
                        color = DeepInk
                    )

                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        listOf(FocusMode.BELAJAR, FocusMode.RISET, FocusMode.NONTON).forEach { m ->
                            FilterChip(
                                selected = snapshot.mode == m,
                                onClick = { onSelectMode(m) },
                                label = { Text(m.displayName) },
                                colors = FilterChipDefaults.filterChipColors(
                                    selectedContainerColor = DeepGreen,
                                    selectedLabelColor = Color.White
                                )
                            )
                        }
                    }

                    Text(
                        text = snapshot.mode.subtitle,
                        fontSize = 13.sp,
                        color = MutedTeal
                    )

                    HorizontalDivider(color = Color(0xFFE7F0EC))

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Durasi fokus", fontWeight = FontWeight.SemiBold, color = DeepInk)
                        Text(
                            "${snapshot.configuredMinutes} menit",
                            fontWeight = FontWeight.Bold,
                            color = DeepGreen
                        )
                    }

                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(15, 25, 50, 90).forEach { preset ->
                            FilterChip(
                                selected = snapshot.configuredMinutes == preset,
                                onClick = { onSelectMinutes(preset) },
                                label = { Text("${preset}m") }
                            )
                        }
                    }

                    Slider(
                        value = snapshot.configuredMinutes.toFloat(),
                        onValueChange = { onSelectMinutes(it.roundToInt().coerceIn(1, 180)) },
                        valueRange = 5f..180f,
                        colors = SliderDefaults.colors(
                            thumbColor = DeepGreen,
                            activeTrackColor = DeepGreen
                        )
                    )
                }
            }
        }

        if (!snapshot.isActive && !snapshot.lastSummary.isNullOrBlank()) {
            Card(
                colors = CardDefaults.cardColors(containerColor = Color(0xFFE1EEE6)),
                shape = RoundedCornerShape(16.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text(
                    text = snapshot.lastSummary,
                    color = DeepInk,
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Medium,
                    modifier = Modifier.padding(14.dp)
                )
            }
        }

        // Metrics Card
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
                    text = "Ringkasan Pemantauan",
                    fontSize = 17.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                MetricRow("Perpindahan video pendek", "${snapshot.moves} (${snapshot.warns} peringatan)")
                MetricRow("Jeda feed 2 menit", "${snapshot.locks} kali (${snapshot.overrides} dibatalkan)")
                MetricRow("Pesan WhatsApp", "${snapshot.waTotal} (${snapshot.waUrgent} urgen · ${snapshot.waHeld} ditunda)")
                MetricRow("Total notifikasi diproses", "${snapshot.notifTotal} (${snapshot.notifUrgent} urgen)")
                MetricRow("Promo prioritas rendah", "${snapshot.notifLow} (${snapshot.notifHeld} ditunda)")
                val fragDisplay = snapshot.fragmentationIndex?.let {
                    String.format(Locale.ROOT, "%.1f interupsi/jam", it)
                } ?: "Tampil mulai menit ke-1 sesi"
                MetricRow("Fragmentation Index", fragDisplay)
                if (snapshot.errors > 0) {
                    MetricRow("Kegagalan layanan", "${snapshot.errors}")
                }
            }
        }
    }
}

@Composable
private fun StatusPill(label: String, active: Boolean) {
    Surface(
        color = if (active) Color(0x2EBEF5C7) else Color(0x22FFFFFF),
        shape = RoundedCornerShape(12.dp)
    ) {
        Text(
            text = label,
            color = if (active) MintAccent else Color(0xFFCBDAD5),
            fontSize = 12.sp,
            fontWeight = FontWeight.Medium,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
        )
    }
}

@Composable
private fun MetricRow(label: String, value: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(text = label, fontSize = 14.sp, color = MutedTeal)
        Text(text = value, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = DeepInk)
    }
}
