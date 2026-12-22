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
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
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
import id.deepfocus.mobile.domain.DigestItem
import id.deepfocus.mobile.domain.FocusMode
import id.deepfocus.mobile.ml.PageResult
import id.deepfocus.mobile.ml.UrgencyResult
import id.deepfocus.mobile.ui.theme.AlertRed
import id.deepfocus.mobile.ui.theme.DeepGreen
import id.deepfocus.mobile.ui.theme.DeepInk
import id.deepfocus.mobile.ui.theme.FogBg
import id.deepfocus.mobile.ui.theme.MutedTeal
import id.deepfocus.mobile.ui.theme.SoftMint
import id.deepfocus.mobile.ui.theme.WarnAmber
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun CheckerScreen(
    activeMode: FocusMode,
    isOnBreak: Boolean,
    digestItems: List<DigestItem>,
    onClassifyMessage: (text: String, priority: Boolean) -> UrgencyResult,
    onClassifyPage: (title: String, url: String) -> PageResult,
    onClearDigest: () -> Unit
) {
    val scroll = rememberScrollState()
    var messageInput by remember { mutableStateOf("") }
    var isPriority by remember { mutableStateOf(false) }
    var msgResult by remember { mutableStateOf<UrgencyResult?>(null) }

    var pageTitle by remember { mutableStateOf("") }
    var pageUrl by remember { mutableStateOf("") }
    var pageResult by remember { mutableStateOf<PageResult?>(null) }

    val timeFormat = remember { SimpleDateFormat("HH:mm:ss", Locale.ROOT) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(FogBg)
            .verticalScroll(scroll)
            .padding(horizontal = 18.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text(
            text = "Periksa AI & Digest",
            fontSize = 22.sp,
            fontWeight = FontWeight.Bold,
            color = DeepInk
        )

        // 1. Manual Message Urgency Checker (parity with extension popup)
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
                    text = "Periksa Urgensi Pesan",
                    fontSize = 17.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                Text(
                    text = "Tempel isi pesan untuk diuji oleh model lokal (ID/EN). Hasil hanya saran dan tidak mengubah notifikasi perangkat.",
                    fontSize = 13.sp,
                    color = MutedTeal
                )
                OutlinedTextField(
                    value = messageInput,
                    onValueChange = { if (it.length <= 1500) messageInput = it },
                    label = { Text("Isi pesan") },
                    placeholder = { Text("Contoh: Promo gratis ongkir hari ini! atau Rapat dimajukan 5 menit lagi") },
                    minLines = 2,
                    maxLines = 4,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Checkbox(
                        checked = isPriority,
                        onCheckedChange = { isPriority = it }
                    )
                    Text(
                        text = "Panggilan atau kontak prioritas",
                        fontSize = 14.sp,
                        color = DeepInk
                    )
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = {
                            if (messageInput.isNotBlank()) {
                                msgResult = onClassifyMessage(messageInput.trim(), isPriority)
                            }
                        },
                        enabled = messageInput.isNotBlank(),
                        colors = ButtonDefaults.buttonColors(containerColor = DeepGreen),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text("Periksa Pesan")
                    }
                    OutlinedButton(
                        onClick = {
                            messageInput = ""
                            isPriority = false
                            msgResult = null
                        },
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text("Hapus")
                    }
                }

                msgResult?.let { r ->
                    val pct = (r.score * 100).toInt()
                    val bg = if (r.shouldDeliverNow) Color(0xFFFEF2F2) else SoftMint
                    val fg = if (r.shouldDeliverNow) AlertRed else DeepGreen
                    Surface(
                        color = bg,
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(modifier = Modifier.padding(14.dp)) {
                            Text(
                                text = "${r.label} · ${if (r.shouldDeliverNow) "Baca sekarang" else "Bisa ditunda"}",
                                color = fg,
                                fontWeight = FontWeight.Bold,
                                fontSize = 15.sp
                            )
                            Text(
                                text = "Skor relatif: $pct%${if (isOnBreak) " · Mode istirahat melonggarkan kebijakan" else ""}",
                                color = DeepInk,
                                fontSize = 13.sp
                            )
                        }
                    }
                }
            }
        }

        // 2. Manual Page Relevance Checker (Tanh MLP + Domain Prior)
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
                    text = "Periksa Relevansi Halaman",
                    fontSize = 17.sp,
                    fontWeight = FontWeight.Bold,
                    color = DeepInk
                )
                Text(
                    text = "Model 6-kelas lokal (Tanh Neural + Prior Domain) mengikuti mode aktif: ${activeMode.displayName}.",
                    fontSize = 13.sp,
                    color = MutedTeal
                )
                OutlinedTextField(
                    value = pageTitle,
                    onValueChange = { if (it.length <= 320) pageTitle = it },
                    label = { Text("Judul halaman / video") },
                    placeholder = { Text("Contoh: Flash Sale Sepatu Diskon 80% atau Algoritma Graf MIT") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(
                    value = pageUrl,
                    onValueChange = { pageUrl = it },
                    label = { Text("Domain atau URL (opsional)") },
                    placeholder = { Text("Contoh: tokoku.id/promo atau ocw.mit.edu/courses") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = {
                            if (pageTitle.isNotBlank() || pageUrl.isNotBlank()) {
                                pageResult = onClassifyPage(pageTitle.trim(), pageUrl.trim())
                            }
                        },
                        enabled = pageTitle.isNotBlank() || pageUrl.isNotBlank(),
                        colors = ButtonDefaults.buttonColors(containerColor = DeepGreen),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text("Periksa Halaman")
                    }
                    OutlinedButton(
                        onClick = {
                            pageTitle = ""
                            pageUrl = ""
                            pageResult = null
                        },
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text("Hapus")
                    }
                }

                pageResult?.let { p ->
                    val pct = (p.score * 100).toInt()
                    val bg = if (p.shouldAlert) Color(0xFFFFF7ED) else SoftMint
                    val fg = if (p.shouldAlert) WarnAmber else DeepGreen
                    Surface(
                        color = bg,
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(modifier = Modifier.padding(14.dp)) {
                            Text(
                                text = "${p.label} · ${p.policyAction}",
                                color = fg,
                                fontWeight = FontWeight.Bold,
                                fontSize = 15.sp
                            )
                            Text(
                                text = "Skor: $pct% · Mesin: ${if (p.usedNeuralModel) "Tanh Neural" else "Linear + Prior Domain"}",
                                color = DeepInk,
                                fontSize = 13.sp
                            )
                        }
                    }
                }
            }
        }

        // 3. In-Memory Session Digest
        Card(
            colors = CardDefaults.cardColors(containerColor = Color.White),
            shape = RoundedCornerShape(20.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "Digest Notifikasi Sesi",
                        fontSize = 17.sp,
                        fontWeight = FontWeight.Bold,
                        color = DeepInk
                    )
                    if (digestItems.isNotEmpty()) {
                        OutlinedButton(onClick = onClearDigest, shape = RoundedCornerShape(10.dp)) {
                            Text("Bersihkan", fontSize = 12.sp)
                        }
                    }
                }
                Text(
                    text = "Hanya disimpan di memori (RAM) selama sesi berjalan. Isi pesan mentah tidak pernah dicatat.",
                    fontSize = 13.sp,
                    color = MutedTeal
                )

                if (digestItems.isEmpty()) {
                    Text(
                        text = "Belum ada notifikasi yang dievaluasi pada sesi ini.",
                        fontSize = 14.sp,
                        color = MutedTeal,
                        modifier = Modifier.padding(vertical = 8.dp)
                    )
                } else {
                    digestItems.forEachIndexed { idx, item ->
                        if (idx > 0) HorizontalDivider(color = Color(0xFFE7F0EC))
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(vertical = 6.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = item.appLabel,
                                    fontWeight = FontWeight.SemiBold,
                                    color = DeepInk,
                                    fontSize = 14.sp
                                )
                                Text(
                                    text = "${item.categoryLabel} · ${item.scorePercent}% · ${timeFormat.format(Date(item.timestampMillis))}",
                                    color = MutedTeal,
                                    fontSize = 12.sp
                                )
                            }
                            Surface(
                                color = if (item.wasSnoozed) Color(0xFFFFF7ED) else SoftMint,
                                shape = RoundedCornerShape(10.dp)
                            ) {
                                Text(
                                    text = if (item.wasSnoozed) "Ditunda" else "Lolos",
                                    color = if (item.wasSnoozed) WarnAmber else DeepGreen,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
