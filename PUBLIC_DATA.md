# DeepFocus · Eksperimen 17 Desember 2026

Status **belum layak rilis**. Model baru mengganti jalur inferensi default pesan dan halaman. Jangan aktifkan pemblokiran sistem. Pengujian ini mengukur kecocokan terhadap label pengganti. Akurasi notifikasi Indonesia di perangkat nyata masih belum diketahui.

## Hasil uji setelah pemilihan model

| Tugas | n | Mayoritas | Aturan lama | Klasifikasi | Macro-F1 | Keputusan Belajar |
|---|---:|---:|---:|---:|---:|---:|
| Urgensi forum | 4.327 | 61,01% | 61,15% | 69,68% | 58,28% | 77,26% |
| Kategori halaman | 86 | 25,58% | 19,77% | 55,81% | 51,06% | 65,12% |

- Dari 736 posting urgen, 608 diprediksi urgen dan 649 diteruskan. Ada 87 yang tertahan (11,82%). Dari 3.591 posting lain, 897 diteruskan. Kelas Penting–tunda paling sulit, hanya 193 dari 951 tepat. Skala urgensi forum tidak mengukur nilai personal pesan.
- Dari 34 halaman produktif, 33 diizinkan dan satu diberi peringatan. Dari 35 yang seharusnya diblokir, 17 diblokir, 16 lolos dan dua diberi peringatan. Hanya tiga dari 12 halaman pendidikan terklasifikasi tepat. Judul pendek dan situs dengan banyak tujuan sulit dibedakan.
- Keputusan acuan memakai kebijakan Belajar atas label referensi dengan skor penuh. Ini simulasi kebijakan, tanpa penilaian independen atas tindakan. Skor di bawah 0,55 meloloskan aktivitas. Skor model tidak menjamin peluang benar.
- [Laporan](public_test.json) berisi precision, recall, F1, FPR, FNR dan matriks per kelas. Baris aktual, kolom prediksi. error_indices mengelompokkan semua kesalahan berdasarkan label dan tindakan, indeks mulai nol pada urutan uji. Interval binomial mengasumsikan observasi independen. Pengelompokan situs dan templat membatasi interpretasinya.

## Data dan pemisahan

1. [Stanford.csv](https://github.com/pcla-code/forum-posts-urgency) berisi 29.604 posting. Pemetaan eksperimental Urgency_1_7 memakai ≥5 untuk Urgen, ≥3 sampai <5 untuk Penting–tunda dan sisanya Tidak penting. Terdapat 116 baris dengan label bertentangan setelah normalisasi. Sumber asli dipertahankan. Setelah deduplikasi dan pengecualian konflik, pembagian berdasarkan 12 token awal menghasilkan 20.181 / 4.324 / 4.327. Penulis dan mata kuliah berbeda tidak dijamin. Bahasa Inggris dan populasi forum membatasi transfer.
2. [SMS Indonesia](https://www.kaggle.com/datasets/bobsteward/dataset-sms-spam-indonesia) hanya untuk training. Sebanyak 568 contoh promo atau penipuan mendapat label awal Tidak penting, 80 SMS biasa mendapat anotasi eksploratif oleh asisten tanpa anotator kedua. Label ini belum memenuhi standar responden. Jalur pesan juga memakai 198 contoh sintetis. Data didominasi kelas negatif.
3. Sebanyak 612 judul publik dikumpulkan dari pencarian terarah menggunakan [daftar kueri](web_queries.json). Label awal menurut kategori kueri ditinjau sebagian. Dua baris berkonflik. Setelah deduplikasi, pengecualian konflik dan judul regresi, 421 / 81 / 86 judul dipisah menurut situs sumber. Tambahan 216 contoh sintetis hanya untuk training. Domain publik dan judul normalisasi dicek lintas partisi. Situs dapat memiliki alias. Kueri berkategori menyebabkan bias seleksi. Kelas tidak mewakili distribusi riwayat browser.
4. Tidak ada contoh yang dibuang karena salah prediksi. Uji publik ini kini diketahui. Gunakan kelompok baru untuk konfirmasi berikutnya.

## Percobaan

[Riwayat validasi](public_validation.json) mencakup Multinomial NB, regresi logistik dua nilai C, SVM linear, pembobotan contoh, temperatur, ambang Urgen dan pembanding Random Forest. IDF hanya berasal dari train. Bobot int8 dievaluasi setelah kuantisasi. Seleksi model linear pesan menggunakan macro-F1 ditambah 0,15 kali recall Urgen. Halaman memakai jumlah akurasi dan macro-F1. Jalur utama pesan memilih regresi logistik, sedangkan jalur Indonesia memilih SVM lewat lima fold berkelompok. Pemilihan bahasa dengan dua penanda kata Inggris rentan pada pesan pendek dan campuran. Aturan insiden mengutamakan bantuan langsung. Halaman memakai NB dan petunjuk semantik dengan bobot 0,2 yang menaikkan validasi dari 61 ke 63 benar dari 81. Frekuensi domain hanya berasal dari train.

Regresi pada kasus pengembangan yang sudah dilihat, termasuk saat merancang aturan, tidak boleh dianggap uji baru. Label pesan naik dari 44 ke 47 benar dari 54, tindakan dari 44 ke 48. Pada tahap sebelum tambahan aturan insiden, label pesan hanya 38 dari 54. Label halaman naik dari 10 ke 16 dari 18, tindakan dari 11 ke 16. Pencegahan scrolling tidak berubah. benchmark_context.py menguji 28 skenario bersih dan enam gangguan sensor secara terpisah.

## Replikasi

Aplikasi dan notebook memuat bobot tanpa data mentah. Untuk training ulang siapkan private/Stanford.csv, private/sms.csv melalui prepare.py dan private/web.json berupa larik objek dengan title, host, site dan label numerik sesuai urutan deepfocus.LABELS. Hasil pencarian dapat berubah. Koreksi posisi baris dan anotasi sementara hanya aktif jika hash masukan cocok. Arsip tidak memuat data mentah. Tanpa snapshot yang sama, training ulang adalah eksperimen baru.

| Berkas lokal | SHA-256 |
|---|---|
| Stanford.csv | ed0a6acfa3ab167107e7cc1f740a02b96dfd75e8b5dc276dea12cfe8e219a5ec |
| sms.csv | d62a239007a4472519bfc282772c8b5e48deae53fbd87f01ed5a0640a0db0fea |
| web.json | 1599fc74039ac366c37fc4713b608bdbf49bb13f0eb7020e77633537bfedb355 |

Jalankan python train_public.py pada branch eksperimen, kemudian python public_benchmark.py setelah penguncian model. Sinkronkan notebook melalui python sync_notebook.py. Hasil uji lapangan sesungguhnya memerlukan persetujuan, dua anotator independen, rekonsiliasi, pemisahan pengguna dan pengujian prospektif. Lihat README.md. Jangan menyetel parameter dari hasil uji publik di atas.
