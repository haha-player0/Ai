# DeepFocus Android · v0.13 (Kotlin + Jetpack Compose)

Aplikasi Android native (minSdk 28 / Android 9+, targetSdk 35) yang mengimplementasikan seluruh fungsi inti **DeepFocus** secara 100% lokal di perangkat tanpa akun, server, atau izin `INTERNET`.

## Fitur Utama

1. **Sesi Fokus & Mode Aktivitas** (`Belajar`, `Riset`, `Nonton`)
   - Durasi fokus fleksibel 1–180 menit dengan timer monoton (`elapsedRealtime` + `BOOT_COUNT`).
   - Mode **Istirahat** dengan anggaran 5 menit yang mereset streak video pendek dan mempertahankan sisa anggaran bila kembali fokus lebih awal (timer utama tetap berjalan).
   - Ringkasan pemantauan dan **Fragmentation Index** (interupsi/jam mulai menit ke-1).
2. **Anti-Doomscrolling Video Pendek** (`FeedWatchService` · `AccessibilityService`)
   - Memantau perpindahan manual pada **YouTube Shorts**, **Instagram Reels**, **Facebook Reels**, **TikTok For You**, serta aplikasi uji **FeedLab**.
   - Mengabaikan autoplay, komentar, Marketplace, profil, dan toko.
   - Ambang kebijakan: perpindahan ke-4 menampilkan peringatan (*Warn*), ke-6 menjeda interaksi feed selama 120 detik (*Restrict*) dengan tombol *Kembali ke beranda* atau *Batalkan jeda*.
3. **Gerbang Urgensi Notifikasi & Pemeriksa Pesan Manual** (`NotificationGateService` + `UrgencyClassifier`)
   - Klasifikasi 3 kelas (`Urgen`, `Penting–tunda`, `Tidak penting`) memakai model bilingual ID/EN dari `extension/bundle.js` ditambah aturan keselamatan darurat.
   - Penundaan promo opsional (opt-in, maks. 5 menit) khusus promo berisiko rendah dari Shopee, Tokopedia, Lazada, atau `FeedLab`.
   - **Digest Sesi (RAM-only)** untuk meninjau ringkasan notifikasi tanpa menyimpan teks mentah ke disk.
   - **Pemeriksa Pesan Manual** di tab *Periksa* (paritas dengan popup Web Extension).
4. **Klasifikasi Relevansi Halaman 6-Kelas** (`PageClassifier`)
   - Mendukung model neural **Tanh MLP** (`page_net.json` dari `extension/page_data.js`) dengan fallback otomatis ke model linear + prior domain (`attention.json`).
   - Kebijakan mengikuti mode aktif (`Belajar`/`Riset` memperingatkan Streaming, Feed sosial, Belanja; `Nonton` mengizinkan Streaming).

## Struktur Modul Gradle

- `:app` (`id.deepfocus.mobile`) — Aplikasi utama DeepFocus (Jetpack Compose Material 3 + Services + On-Device ML).
- `:feedlab` (`id.deepfocus.feedlab`) — Aplikasi uji terkontrol untuk pengujian di Android Emulator.

## Build & Jalankan di Android Emulator

1. (Opsional, bila bobot di `extension/` berubah) Sinkronkan aset ML:
   ```bash
   python3 android/sync_assets.py
   ```
2. Buka folder `android/` di **Android Studio**, atau build langsung dari terminal:
   ```bash
   cd android
   ./gradlew testDebugUnitTest
   ./gradlew :app:assembleDebug :feedlab:assembleDebug
   ```
3. Pasang kedua APK ke Android Emulator yang sedang berjalan:
   ```bash
   adb install -r app/build/outputs/apk/debug/app-debug.apk
   adb install -r feedlab/build/outputs/apk/debug/feedlab-debug.apk
   ```
   *(Build debug menandatangani `:app` dan `:feedlab` dengan keystore debug yang sama sehingga verifikasi tanda tangan `FeedLab` di `FeedWatchService` dan `NotificationGateService` langsung aktif.)*
4. Di Emulator:
   - Buka **DeepFocus** → tab **Pengaturan** → aktifkan izin **Aksesibilitas** dan **Akses Notifikasi**.
   - Kembali ke tab **Fokus** → tekan **Mulai fokus**.
   - Buka **FeedLab** → geser kartu ke atas 4× untuk menguji *Warn*, lanjutkan hingga 6× untuk menguji *Restrict* 120 detik, serta uji tombol *Shorts / Marketplace*, *Autoplay*, *Notif Darurat*, dan *Notif Promo*.
