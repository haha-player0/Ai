# Catatan pengujian Android 0.12 • 22 Desember 2026

## Kontrak uji

- Pemasangan bersih di emulator AOSP. Catat versi, ukuran layar, status boot dan status tiap layanan. Gunakan ADB hanya di emulator uji kosong. Di ponsel, masing-masing izin harus disetujui sendiri melalui Pengaturan.
- Mulai sesi melalui layar DeepFocus. Buka FeedLab. Uji swipe satu per satu, lihat peringatan keempat, lanjut dua kali, periksa overlay dan tombol pembatalan. Ulangi untuk jeda sampai habis. Ketika Marketplace dipilih, swipe seharusnya tidak dihitung. Autoplay yang hanya mengubah pilihan tidak boleh menaikkan hitungan.
- Kirim notifikasi Darurat dan Promo dari FeedLab. Periksa notifikasi aktif dan antrean snooze Android, bukan hanya angka ringkasan aplikasi. Uji sebelum dan sesudah mengaktifkan penundaan. Ulangi saat istirahat dan setelah mengakhiri fokus. Uji aplikasi lain sebagai kontrol negatif.
- FeedLab adalah Activity Android berbeda dengan tampilan kartu. Sentuhan pengguna pada kartu menghasilkan AccessibilityEvent berindeks dan berjarak satu layar. Tidak ada API untuk mengirim putusan langsung ke DeepFocus. FeedLab tidak memutar video produksi. Layanan hanya menerima FeedLab dengan tanda tangan yang sama.
- Hasil simulator desktop lama, keberhasilan instalasi dan kecocokan label model tidak digunakan untuk menghitung akurasi lapangan.

## Pemeriksaan model

Bangun APK sebelum menjalankan `ORG_JSON_JAR=/path/to/json-20240303.jar python android/tests/compare.py`. Pengujian memerlukan korpus lokal, Node dan JDK. Dua adapter di direktori tests hanya menyediakan pembacaan aset dan Base64 pada JVM. Keduanya tidak masuk APK.

Pada 1.500 SMS publik, keputusan Java sebelum perlindungan tambahan cocok dengan 1.500 keputusan JavaScript pada ambang prioritas rendah 0,80. Setelah perlindungan ada 19 perbedaan yang mengarahkan notifikasi ke kategori mendesak. Korpus berlabel spam. Hasil ini mengukur konsistensi port, tidak membuktikan kebenaran urgensi atau keamanan penundaan.

## Validasi lapangan yang masih diperlukan

Uji aplikasi asli menggunakan perangkat dan akun milik peserta yang bersedia. Sertakan YouTube Shorts dan video biasa, profil dan Reels, TikTok Shop dan For You, Marketplace, komentar, koneksi lambat, autoplay, layar terkunci, proses layanan dimatikan, reboot, penghemat baterai dan pencabutan izin. Periksa juga Android 13 sampai versi target, termasuk pembatasan akses aplikasi yang diinstal dari berkas. Perangkat Vivo dan Android dengan pembatasan proses latar memerlukan pengujian khusus.

Kunci versi sebelum uji final. Pisahkan kelompok peserta dan waktu uji dari data pengembangan. Cocokkan hitungan dengan perpindahan aktual, catat keputusan per rangkaian dan waktu intervensi. Ukur kegagalan sensor juga saat aplikasi sama sekali tidak menghasilkan event. Untuk pesan, ambil label dari penerima sebelum memperlihatkan rekomendasi. Pisahkan urgensi, tindakan Android, suara awal dan pengembalian setelah snooze. Laporkan matriks kesalahan, tingkat alarm palsu, pesan penting yang tertunda, recall, precision, F1 dan interval ketidakpastian per peserta. Target 95–100% belum terverifikasi.
