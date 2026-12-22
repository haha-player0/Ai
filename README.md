# DeepFocus · Penjaga Fokus Berbasis AI untuk Mengurangi Fragmentasi Perhatian Mahasiswa

## Android native

Lihat [panduan Android](android/README.md) dan [catatan uji](android/TESTS.md). Beta desktop tetap tersedia terpisah.

[Eksperimen neural 0.10 dan hasil per fungsi](NN_RESULTS.md) · Model halaman Tanh lokal dengan fallback. Untuk melatih ulang dan mengekspor bobot neural lihat laporan.
Bobot extension/page_data.js tersedia dalam ZIP pribadi dan bisa dihasilkan dengan export_neural.py. Checkout Git tanpa bobot otomatis memakai model halaman sebelumnya.

## Mulai dari browser desktop

Untuk penggunaan harian, ikuti [panduan instalasi Chrome dan Edge](MULAI_DEEPFOCUS.txt). Gunakan folder extension yang dibundel, tanpa Python, akun, atau server. Lakukan pemuatan ulang ekstensi setelah pembaruan. Paket pengguna hanya berisi extension dan panduan. Jangan membagikan arsip riset kepada peserta.

- Versi 0.11 memantau feed otomatis selama sesi, termasuk saat popup ditutup. Buka ikon untuk melihat status deteksi dan hitungan per tab. Istirahat mereset hitungan. Tidak perlu memasukkan contoh aktivitas. Pengujian otomatis memakai simulasi DOM dan API ekstensi.
- Mulai fokus untuk mengaktifkan timer dan intervensi pada Shorts, Reels serta TikTok For You. Aturan diterapkan pada perpindahan yang terdeteksi dalam satu tab. Batas waktu pembatasan berlaku lintas feed selama sesi. Mode istirahat menangguhkan intervensi.
- Opsi kategori halaman tambahan memakai model publik lokal dengan batas skor 0,75 untuk mengingatkan pengguna pada prediksi belanja, feed, atau streaming di luar mode Nonton. Keempat platform video ditangani khusus. Skor bukan probabilitas terkalibrasi. Situs lain tidak dikunci otomatis.
- Pesan diperiksa secara manual di popup. Notifikasi sistem tetap berfungsi. Tidak ada integrasi Android atau WhatsApp.
- Ekstensi hanya berjalan di HTTPS yang diizinkan dan tidak memakai layanan analitik. Untuk pengembangan, jalankan python build_extension.py setelah bobot berubah. Jalankan python -m unittest dengan Node 20+ untuk tes paritas dan alur simulasi. Pemeriksaan perangkat nyata tetap diperlukan.

## Studi terkontrol opsional

Buka DeepFocus_Uji.html secara lokal atau /uji di aplikasi Python. Ini jalur terpisah dengan skenario fiktif dan keputusan model yang dibekukan oleh pilot.py. Tutup ekstensi selama studi agar pengukuran tidak tercampur. Kode peserta tidak diperlukan untuk penggunaan harian. Latihan 60 detik tidak direkam. Gunakan satu tab dan satu perangkat. Kode P01 sampai P20 dialokasikan berurutan oleh fasilitator, satu kode per peserta. Gunakan persetujuan tertulis terpisah sebelum studi dan sepakati penyimpanan serta penghapusan hasil. Jangan menyertakan identitas dalam JSON.

Kumpulkan JSON peserta yang bersedia ke private/pilot lalu jalankan python pilot_results.py. Berkas mentah tidak ditimpa. Hasil agregasi ulang menggantikan hasil.csv. Periksa keterlambatan, tab tersembunyi dan pemuatan ulang sebelum interpretasi. Pergantian tugas adalah pembukaan halaman simulasi, bukan pemantauan aktivitas komputer lain. Waktu respons sampai menekan Saya lihat dihitung sejak detik 620 dan dibatasi pada 580 detik jika tidak diakui. Laporkan juga jumlah respons yang hilang. SUS terjemahan kerja diisi hanya untuk kondisi DeepFocus. Wilcoxon hanya untuk 10–20 pasangan lengkap berurutan seimbang. Tes simulasi tidak dihitung sebagai partisipan manusia.


## Laboratorium model lokal

[Sampel publik 22 Desember dan metode evaluasi](RESEARCH_SAMPLE.md) · 1.500 SMS dan 1.200 judul dari klik peserta. Data baris tersedia di arsip lokal saja.

Dua klasifikator membantu mahasiswa menyaring pesan dan menilai relevansi halaman saat belajar. [Buka eksperimen model publik di Colab](https://colab.research.google.com/github/haha-player0/Ai/blob/deepfocus-context/Attention_Fragmentation.ipynb). Gunakan **Runtime → Run all**, kemudian coba formulir di bagian 4. Gunakan contoh fiktif di cloud.

**Eksperimen belum lolos target 95% per fungsi. Jangan merge.** Baca [hasil uji publik dan keterbatasan](PUBLIC_DATA.md) serta [catatan eksperimen dan protokol lapangan](EXPERIMENTS.md).

## Kandidat dengan konteks tambahan

Jalankan `python app.py --candidate` untuk menguji model baru di komputer lokal. Masukkan judul dan domain atau URL publik. Di notebook gunakan `candidate = True` sebelum menjalankan sel simulasi. Hasil [evaluasi berpasangan](REDEVELOPMENT.md) menunjukkan regresi pada filter pesan. Mode awal tetap memakai model sebelumnya. Kedua pilihan hanya untuk eksperimen. Pengiriman ulang event scrolling tersedia pada keduanya.

## Cakupan proposal Kelompok 10

- Gerbang pesan memprediksi Urgen, Penting–tunda, atau Tidak penting. Isi pesan tertahan masuk digest di memori tab. Daftar nama samaran prioritas tetap di tab dan hanya status prioritas diteruskan ke server lokal.
- Klasifikasi halaman dikenakan pada judul dan domain. Gunakan tabel enam kelas di bawah. Keluaran simulasi adalah Izinkan, Peringatkan, atau Blokir. Override berlaku untuk percobaan itu saja.
- Pencegahan doomscrolling merupakan tambahan yang dipertahankan. Batas 4 dan 6 perpindahan hanya berlaku pada feed pendek simulasi. Istirahat melonggarkan kebijakan pesan dan halaman, sementara pengaman scrolling tetap bekerja secara independen.
- Timer sesi tetap berjalan saat jeda. Anggaran jeda dapat diatur dari awal, default lima menit. Kembali fokus lebih awal menyisakan sisa anggaran. Mode Istirahat tersendiri mengikuti durasi sesi.
- Evaluasi proposal mengukur macro-F1 pesan ≥0,85, recall Urgen ≥0,90, akurasi halaman ≥0,85 dan inferensi ≤1 detik. Syarat rilis tambahan pengguna tetap ≥95% per fungsi pada data nyata. Tidak ada rilis otomatis.

## Aplikasi web lokal

Dari folder repo dengan Python 3.12, gunakan virtual environment baru.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Untuk macOS atau Linux gunakan source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
python app.py
```

Buka http://127.0.0.1:8765 di komputer yang sama. Tekan Ctrl+C untuk berhenti. Aplikasi memuat bobot lokal public_weights.json. Mode default, Colab, evaluate.py dan field.py memakai model publik yang sama. Gunakan mode ini hanya untuk simulasi. Belum aman untuk menahan pesan masuk secara otomatis. Opsi --real menjalankan pelatihan terpisah pada berkas responden.

1. Pilih Belajar dan timer 20 menit. Coba “promo gratis ongkir”, lalu ulangi dengan Prioritas. Buka digest untuk membaca pesan tertahan.
2. Cek “feed teman” di instagram.com. Pilih Istirahat 5 menit dan cek ulang. Jeda berakhir otomatis saat anggaran habis atau sesi selesai. Pengguna bisa kembali lebih awal.
3. Koreksi label dengan menu Salah? atau pilih Izinkan sekali. Koreksi disimpan untuk ditinjau, tidak melatih ulang model secara otomatis.
4. Akhiri sesi untuk membuka digest. Sesi baru atau refresh menghapus isi digest dari tampilan. Aplikasi adalah simulasi input manual. Tidak ada akses ke WhatsApp, tab browser, atau notifikasi sistem.

SQLite lokal di focus.sqlite menyimpan ID acak, waktu relatif, mode, jenis event, label, skor, keputusan dan koreksi. Teks, domain dan identitas kontak tidak dicatat. Hapus file tersebut setelah aplikasi ditutup sesuai masa retensi yang disepakati. Simpan folder proyek di luar sinkronisasi cloud.

## Kebijakan awal

Panggilan, kontak prioritas, indikasi bahaya dan perubahan acara yang harus segera direspons mendapat jalur langsung. Skor di bawah 0,55 juga lolos. Skor bersifat relatif, termasuk softmax atas margin Linear SVM. Belum ada kalibrasi. Tabel berikut berlaku untuk prediksi lain.

| Mode | Pesan langsung | Izinkan | Peringatkan | Blokir |
|---|---|---|---|---|
| Belajar / Riset | Urgen | Pendidikan, pekerjaan | Lainnya | Streaming, feed sosial, belanja |
| Nonton | Urgen | Pendidikan, streaming | Pekerjaan, lainnya | Feed sosial, belanja |
| Istirahat | Semua | Semua | — | — |

Mode Belajar dan Riset sementara memakai aturan yang sama. Fragmentation Index = (pesan disampaikan + percobaan yang diperingatkan atau diblokir) / jam sesi, ditampilkan mulai menit pertama. Blok fokus terpanjang dihitung di antara interupsi dan mengecualikan istirahat. Indeks menghitung seluruh sesi termasuk istirahat.

## Pelatihan lokal dengan data nyata

Jangan commit data mentah, data responden, nama, log, atau hasil pribadi. Jalankan **python prepare.py** untuk membuat formulir kosong dan mengunduh sumber publik ke private/. Bila unduhan gagal, simpan [Kamus Alay](https://github.com/nasalsabila/kamus-alay/blob/master/colloquial-indonesian-lexicon.csv) sebagai private/kamus.csv (kolom slang dan formal) dan ekstrak [SMS Spam Indonesia](https://www.kaggle.com/datasets/bobsteward/dataset-sms-spam-indonesia) ke private/raw_sms.csv (Teks dan label). Jalankan ulang. Verifikasi versi, lisensi dan jumlah baris masing-masing. Skrip mempertahankan satu padanan per kata. Apabila sumber asli sudah tersedia sebagai test_input.csv, skrip menggunakan berkas itu. Versi sumber dapat berbeda dari angka proposal. Demo menyertakan kamus mini.

- private/sms.csv hanya untuk train. Label 1 dan 2 (penipuan/promo) dipetakan ke Tidak penting sebagai label awal di seed_label dan final sesuai proposal. Kolom tersebut bukan penilaian manusia. SMS biasa membutuhkan dua anotator dan final. Jangan gunakan prediksi model sebagai anotasi. Simpan anotasi independen dan isi final setelah rekonsiliasi. Gabungkan ID grup untuk SMS berpola sama, periksa nama yang tersisa, dan tangani duplikat konflik. File SMS opsional bila hanya ingin melatih data responden.
- private/pesan.csv menargetkan sekitar 1.500 pesan terkini. private/halaman.csv menargetkan 1.200 halaman. Hanya masukkan data yang sudah dianonimkan dengan persetujuan tertulis. Ganti nama orang dan institusi sensitif sebelum memasukkan data. Filter otomatis sebatas pola nomor, email, tautan, akun dan nama dalam private/names.txt (opsional, satu per baris). Periksa hasil secara manual.
- Gunakan CSV UTF-8. text berisi pesan atau judul. domain hanya untuk halaman, gunakan host tanpa path, akun atau parameter. group adalah kode templat yang sama untuk semua parafrasa termasuk lintas sumber. register misalnya formal, gaul, campuran atau daerah. priority 1 jika prioritas, selain itu 0. consent harus 1 untuk responden.
- Dua anotator mengisi label_a dan label_b secara independen tanpa melihat prediksi. Untuk responden, sistem menghitung Cohen’s κ per tugas sebelum rekonsiliasi, menolak κ < 0,70 dan membutuhkan final jika berbeda. κ dihitung juga untuk SMS biasa beranotasi bila sampelnya memadai. Kelas awal promosi dan penipuan tidak ikut menghitung κ. Jika rendah, perjelas pedoman dan anotasi ulang. Jangan menyalin label satu sama lain.
- Jalankan **python app.py --real** setelah data siap. Gunakan hanya data terkini yang mewakili populasi target. Kode tidak dapat membuktikan asal, kebaruan, atau persetujuan berdasarkan CSV. Periksa ukuran sampel dan distribusi sebelum menafsirkan hasil.

### Pedoman label

| Nilai persis | Kriteria |
|---|---|
| Urgen | Menunda sampai sesi berakhir dapat menyebabkan kerugian langsung atau tenggat terlewat. |
| Penting–tunda | Perlu ditindaklanjuti tetapi dapat menunggu sampai sesi selesai. |
| Tidak penting | Tidak memerlukan tindakan relevan, misalnya promosi. |
| Pendidikan dan referensi | Materi kuliah, riset, dokumentasi, tutorial termasuk video belajar. |
| Pekerjaan dan produktivitas | Pembuatan dokumen, koordinasi proyek, kalender kerja. |
| Streaming | Film, siaran atau hiburan berdurasi panjang. |
| Feed sosial dan video pendek | Feed, reels, shorts dan beranda sosial. |
| Belanja | Katalog komersial, keranjang atau transaksi. |
| Lainnya | Tujuan lain yang dapat dikenali. |

Nilai tujuan utama judul sebelum domain. Pesan atasan tidak otomatis Urgen. Jika konteks kurang, sisihkan untuk adjudikasi, jangan menebak. Gunakan tanda pisah “–” pada Penting–tunda.

## Evaluasi

Setelah normalisasi dan deduplikasi, cari pemisahan grup mendekati 70/15/15 pada data responden yang meminimalkan selisih proporsi tiap kelas. Tambahkan SMS lama ke train saja. Periksa ukuran aktual karena pembulatan grup dan tambahan SMS mengubah rasio total. Lima fold berkelompok di train memilih parameter berdasarkan macro-F1. TF-IDF di-fit ulang per fold. Validasi memilih model dan ambang Urgen berdasarkan recall sampai 0,90 lalu macro-F1. Untuk halaman gunakan akurasi. Test tidak menentukan pemenang.

Dalam pelatihan sintetis lama lewat deepfocus.train, results/pesan.json dan results/halaman.json memuat pembanding mayoritas, aturan, Naive Bayes, Logistic Regression, Linear SVM dan Random Forest, matriks kebingungan (baris aktual), metrik per kelas, performa per ragam, selisih dengan aturan dan waktu seluruh input uji. Jika nilai validasi seri, dipakai macro-F1 CV terbaik. Dalam mode --real, hasil disimpan untuk validasi saja. Uji eksternal melalui field.py memakai model publik beku, bukan hasil --real. Laporkan juga apakah model mengungguli aturan. Tetapkan data uji sebelum eksperimen akhir dan jangan menyesuaikan model dari hasilnya.

Untuk evaluasi akhir model responden, bekukan kode, versi lingkungan dan data anonim. Jalankan `python final_test.py pesan` dan `python final_test.py halaman` masing-masing sekali. Hanya 15% data responden yang disisihkan dipakai untuk pengujian. Skrip menolak menimpa laporan di private/evaluation. Periksa hasil per kelas, per ragam bahasa, selisih dengan aturan dan ketidakpastian. Jangan ulangi tuning pada hasil tersebut. Perubahan data atau versi pustaka dapat mengubah pembagian, jadi pertahankan versi selama eksperimen.

## Uji pengguna

Jalankan **python study.py 12** sekali untuk membuat private/study.csv dengan urutan acak berimbang untuk 12 peserta (rentang 10–20). Gunakan kode anonim. Minta persetujuan tertulis dan isi consent=1. Dua sesi masing-masing 20 menit, urutan sesuai period. Siapkan materi bacaan, kuis, frekuensi dan tingkat urgensi pesan, serta godaan halaman yang sebanding. Kondisi control tanpa penyaringan, deepfocus menggunakan aplikasi. Pengamat mencatat switches (jumlah pindah tugas), quiz (persen), urgent_seconds (detik hingga menyadari pesan urgen) serta distraction (skala 1–5). Tetapkan aturan untuk pesan yang tidak disadari sebelum uji. Isi sus1 sampai sus10 dari System Usability Scale (1–5) setelah DeepFocus. Jalankan **python study.py** untuk median selisih berpasangan, Wilcoxon dua sisi per metrik, dan median SUS. Belum ada peserta atau hasil uji pengguna.


## Anti-doomscrolling • Versi perpindahan konten

Jalankan Mulai.bat di Windows atau python app.py, lalu buka http://127.0.0.1:8765. Pilih aplikasi dan fitur. Klik konten berikutnya atau geser kartu ke atas. Di Colab gunakan bagian 6. Uji ini berjalan di feed simulasi lokal. Belum ada pembacaan fitur perangkat Android atau pemblokiran aplikasi pihak ketiga.

| Kondisi | Keputusan |
|---|---|
| Video pertama, 0–3 perpindahan, fitur lain atau fitur belum dikenali | Allow |
| Perpindahan manual ke-4 dan ke-5 | Warn |
| Melanjutkan dua kali setelah peringatan | Restrict selama 120 detik |

Sebuah perpindahan berarti media aktif yang berbeda setelah navigasi pengguna. Abaikan scroll komentar, gerakan yang tidak berpindah item, tampilan awal, transisi otomatis dan notifikasi ganda. Hanya Reels Instagram/Facebook, Shorts YouTube, For You TikTok dan feed video pendek lain yang teridentifikasi masuk hitungan. Feed foto, Marketplace, profil dan kelas panjang tetap tersedia meski pembatasan sedang aktif. Keputusan ini khusus detektor scrolling. Filter notifikasi dan penilaian judul halaman merupakan subsistem tersendiri.

Tombol Berhenti atau pindah ke aktivitas lain mengakhiri rangkaian sebelum terjadi pembatasan. Beralih langsung ke feed video pendek lain membawa hitungan sebelumnya. Pembatasan berlaku lintas feed pendek selama server hidup dan berakhir otomatis. Pembatasan memakai jam monoton. Menutup server menghapus status. Gunakan satu server per pengguna. Jangan menganggap hitungan ini bukti langsung seseorang meninggalkan pekerjaan.

API lokal menerima op scroll, platform, activity dan event open, move, auto, gesture, stop atau status. Untuk open, move dan auto, sertakan seq bilangan bulat positif yang terus naik dan item token unik sementara untuk media aktif. Selalu mulai dengan open. Jangan mengirim judul, identitas akun atau isi layar. Seluruh status baru hanya disimpan di memori. Data pribadi versi lama tidak dipakai.

Jalankan python benchmark_context.py dan python -m unittest. Lihat [hasil, kesalahan, dan protokol lapangan](EXPERIMENTS.md). scrolling.py, benchmark_scroll.py dan benchmark_frozen.py hanya untuk reproduksi model lama. Model tersebut tidak lagi dimuat aplikasi.
