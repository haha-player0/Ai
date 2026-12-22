# DeepFocus Android • beta 0.12

Aplikasi Java native untuk Android 9 atau lebih baru. Tidak membutuhkan browser, Python, akun, atau server di perangkat. Instal hanya DeepFocus.apk. FeedLab adalah aplikasi untuk pengujian terkontrol dan tidak diperlukan pengguna.

## Pemakaian

1. Buka DeepFocus. Baca penjelasan aksesibilitas lalu pilih layanan DeepFocus di pengaturan Android bila setuju. Pilih aplikasi yang ingin dipantau.
2. Untuk penilaian pesan, aktifkan akses notifikasi secara terpisah. Pilih Tunda promo hanya bila siap menerima risiko salah tunda. Tanpa opsi itu semua notifikasi tetap lewat.
3. Tentukan durasi. Tekan Mulai fokus, lalu gunakan aplikasi lain. Perpindahan video keempat memunculkan peringatan, keenam menjeda interaksi feed 120 detik atau sampai akhir sesi. Pilih Lanjut, Batalkan jeda, atau Kembali ke beranda. Berpindah aplikasi mengakhiri rangkaian, jeda aktif tetap berlaku saat kembali ke feed. Layar lain tetap dapat digunakan.
4. Istirahat menghentikan pemantauan selama maksimal lima menit dan mereset rangkaian. Timer tetap berjalan. Akhiri fokus menghentikan intervensi baru. Hapus data lokal untuk membersihkan pengaturan, status dan ringkasan. Cabut kedua izin di pengaturan sistem untuk memutus layanan.

## Audit beta desktop

|Komponen|Keputusan Android|
|---|---|
|watch.js, gesture browser, alamat video|Diganti oleh AccessibilityService, pemeriksaan penanda feed, dimensi, perubahan indeks atau penanda konten, serta arah perpindahan.|
|worker.js, alarm dan status tab|Diganti oleh timer elapsedRealtime dan nomor boot. Sesi bisa diteruskan setelah proses tersambung lagi pada boot yang sama. Restart perangkat mengakhiri sesi.|
|Allow, Warn, Restrict|Ambang 4 dan 6 dipertahankan. Overlay aksesibilitas membatasi sentuhan di feed, tidak mengendalikan aplikasi atau menghentikan audio.|
|Klasifikasi urgensi|Bobot linear Indonesia dan Inggris dari bundle.js diekstrak saat build. Java melakukan normalisasi, hashing n-gram, pembobotan TF-IDF, klasifikasi dan pemeriksaan risiko. Ini adaptasi, kesetaraan penuh belum dibuktikan.|
|Popup pesan manual|Diganti NotificationListenerService. Penyaringan opsional memakai snoozeNotification untuk promo berkeyakinan tinggi dari paket yang diizinkan.|
|Jaringan neural halaman dan kategori situs|Tetap tersedia di desktop. Tidak dipakai untuk menyimpulkan tujuan layar Android dari nama aplikasi. Klasifikasi enam kategori website belum tersedia di APK.|
|Dashboard, ekstensi, basis data desktop|Diganti Activity dan preferensi privat Android tanpa sinkronisasi. Data lama tidak diimpor.|
|Simulasi, data publik, studi|Dipertahankan untuk riset. Angka desktop tidak berlaku sebagai akurasi Android.|

## Privasi dan batas teknis

Izin ini sensitif. Aksesibilitas memungkinkan inspeksi antarmuka. Akses notifikasi memberikan visibilitas atas notifikasi yang diizinkan oleh sistem. Pengecekan status sesi dilakukan sebelum pemrosesan. Pemeriksaan node dibatasi pada aplikasi feed pilihan. Tidak ada izin INTERNET, perekaman layar, akses mikrofon atau pencatatan isi pesan. Preferensi mencakup penghitung, timer, paket feed selama rangkaian dan waktu cooldown promo per paket. Deskripsi konten saat ini dipakai sebagai hash sementara dalam RAM bila indeks tidak tersedia. Cadangan aplikasi dinonaktifkan.

Tidak ada proses yang dipaksa selalu hidup. Android mengikat layanan yang disetujui. Force stop, pembatasan baterai, profil kerja, izin yang dicabut dan perubahan OS dapat menghentikan layanan. Selama koneksi terputus event terlewat tidak direkonstruksi. Setelah perangkat dimulai ulang buka aplikasi dan mulai sesi baru. Layar utama menunjukkan status koneksi kedua layanan. Pada perangkat yang membatasi pengaturan aplikasi sideload, periksa kebijakan perangkat dan sumber aplikasi sebelum memberikan izin sensitif.

Deteksi konservatif membutuhkan bukti feed dan gerakan vertikal yang cukup besar. Banyak aplikasi tidak menerbitkan semua sinyal, terutama ketika UI berubah, konten terlambat dimuat atau diputar otomatis. Event selected saja tidak dihitung. Autoplay yang meniru scroll nyata masih dapat menghasilkan alarm keliru. Jeda dapat terlewat jika feed tidak dapat diidentifikasi. Uji tiap kombinasi aplikasi, bahasa dan versi perangkat sebelum mengandalkannya.

Android mengirim event notifikasi setelah posting. Suara awal dapat terdengar. Panggilan, alarm, pesan percakapan dan kategori di luar daftar promo tidak ditunda. Penundaan hanya untuk Shopee Indonesia, Lazada dan Tokopedia yang cocok dengan daftar paket, atau FeedLab dengan tanda tangan yang sama saat pengujian. Ambang prioritas rendah 0,80. Notifikasi tinggi, aksi interaktif, pengecualian DND dan teks berisiko dilewatkan. Android mengelola pengembalian notifikasi sampai 5 menit, termasuk bila sesi dihentikan lebih awal. Penghitung tunda mencatat permintaan yang tidak melempar galat, bukan konfirmasi pengiriman. Tidak menjamin keselamatan pesan penting.

## Build dari root repo

Gunakan JDK 21, Python 3, Android SDK Platform 35 dan Build Tools 35.0.1 di ANDROID_HOME. Tentukan DF_PASS di lingkungan privat, lalu jalankan perintah berikut.

```bash
bash android/build.sh
bash android/build.sh fixture
adb install -r android/out/DeepFocus.apk
adb install -r android/out/FeedLab.apk
```

Simpan keystore lokal di luar git. Skrip memakai DF_KEY atau berkas deepfocus-beta.jks di direktori .android pengguna. Update APK memerlukan kunci penandatangan yang sama. Jangan unggah kunci atau kata sandi ke repositori. Gunakan emulator kosong untuk uji. Pada Android 13+ berikan izin notifikasi untuk FeedLab melalui pengaturan sistem.
