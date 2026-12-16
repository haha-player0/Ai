# DeepFocus · Kelompok 10

Dua klasifikator membantu mahasiswa menyaring pesan dan menilai relevansi halaman saat belajar. [Buka demo sintetis di Colab](https://colab.research.google.com/github/haha-player0/Ai/blob/deepfocus-context/Attention_Fragmentation.ipynb). Gunakan **Runtime → Run all**, kemudian coba formulir di bagian 4. Gunakan contoh fiktif di cloud.

**Eksperimen belum lolos target 95% per fungsi. Jangan merge.** Baca [catatan eksperimen dan protokol lapangan](EXPERIMENTS.md).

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

Setelah training selesai, buka http://127.0.0.1:8765 di komputer yang sama. Tekan Ctrl+C untuk berhenti. Model dilatih ulang saat aplikasi dijalankan. Mode default memakai 180 pesan dan 180 pasangan judul/domain sintetis. Masing-masing berasal dari 60 templat. Hasil hanya untuk pemeriksaan fungsi. Jangan menggunakannya untuk menyimpulkan akurasi dunia nyata.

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

Jangan commit data mentah, data responden, nama, log, atau hasil pribadi. Jalankan **python prepare.py** untuk membuat formulir kosong dan mengunduh sumber publik ke private/. Bila unduhan gagal, simpan [Kamus Alay](https://github.com/nasalsabila/kamus-alay/blob/master/colloquial-indonesian-lexicon.csv) sebagai private/kamus.csv (kolom slang dan formal) dan ekstrak [SMS Spam Indonesia](https://www.kaggle.com/datasets/bobsteward/dataset-sms-spam-indonesia) ke private/raw_sms.csv (Teks dan label). Jalankan ulang. Verifikasi versi, lisensi dan jumlah baris masing-masing. Skrip mempertahankan satu padanan per kata. Versi sumber dapat berbeda dari angka proposal. Demo menyertakan kamus mini.

- private/sms.csv hanya untuk train. Semua SMS memerlukan anotasi urgensi baru. Kategori spam tidak dipakai sebagai label urgensi. Simpan anotasi independen dan isi final setelah rekonsiliasi. Gabungkan ID grup untuk SMS berpola sama, periksa nama yang tersisa, dan tangani duplikat konflik. File SMS opsional bila hanya ingin melatih data responden.
- private/pesan.csv menargetkan sekitar 1.500 pesan terkini. private/halaman.csv menargetkan 1.200 halaman. Hanya masukkan data yang sudah dianonimkan dengan persetujuan tertulis. Ganti nama orang dan institusi sensitif sebelum memasukkan data. Filter otomatis sebatas pola nomor, email, tautan, akun dan nama dalam private/names.txt (opsional, satu per baris). Periksa hasil secara manual.
- Gunakan CSV UTF-8. text berisi pesan atau judul. domain hanya untuk halaman, gunakan host tanpa path, akun atau parameter. group adalah kode templat yang sama untuk semua parafrasa termasuk lintas sumber. register misalnya formal, gaul, campuran atau daerah. priority 1 jika prioritas, selain itu 0. consent harus 1 untuk responden.
- Dua anotator mengisi label_a dan label_b secara independen tanpa melihat prediksi. Untuk responden, sistem menghitung Cohen’s κ per tugas sebelum rekonsiliasi, menolak κ < 0,70 dan membutuhkan final jika berbeda. κ tidak dihitung pada demo atau SMS lama. Jika rendah, perjelas pedoman dan anotasi ulang. Jangan menyalin label satu sama lain.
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

Dalam demo, results/pesan.json dan results/halaman.json memuat pembanding mayoritas, aturan, Naive Bayes, Logistic Regression, Linear SVM dan Random Forest, matriks kebingungan (baris aktual), metrik per kelas, performa per ragam, selisih dengan aturan dan waktu sampai 100 input. Target proposal lama dicatat terpisah. Dalam mode --real, hasil disimpan untuk validasi saja. Uji eksternal melalui field.py memakai model demo beku, bukan hasil --real. Laporkan juga apakah model mengungguli aturan. Tetapkan data uji sebelum eksperimen akhir dan jangan menyesuaikan model dari hasilnya.

## Uji pengguna

Jalankan **python study.py 12** sekali untuk membuat private/study.csv dengan urutan acak berimbang untuk 12 peserta (rentang 10–20). Gunakan kode anonim. Minta persetujuan tertulis dan isi consent=1. Dua sesi masing-masing 20 menit, urutan sesuai period. Siapkan materi bacaan, kuis, frekuensi dan tingkat urgensi pesan, serta godaan halaman yang sebanding. Kondisi control tanpa penyaringan, deepfocus menggunakan aplikasi. Pengamat mencatat switches (jumlah pindah tugas), quiz (persen), urgent_seconds (detik hingga menyadari pesan urgen) serta distraction (skala 1–5). Tetapkan aturan untuk pesan yang tidak disadari sebelum uji. Isi sus1 sampai sus10 dari System Usability Scale (1–5) setelah DeepFocus. Jalankan **python study.py** untuk median selisih berpasangan, Wilcoxon dua sisi per metrik, dan median SUS. Belum ada peserta atau hasil uji pengguna.

## Fitur tambahan · Anti-doomscrolling

Buka bagian 6 di Colab atau kartu Anti-doomscrolling di web, termasuk sebelum memulai sesi fokus. Isi durasi, frekuensi scroll, apakah aplikasi dibuka tanpa rencana, menit sejak jeda, dan jenis aplikasi. Coba 45 menit, 35 scroll/menit, tanpa rencana, 50 menit sejak jeda, media sosial. Bandingkan dengan 2 menit, 1 scroll/menit, terencana, 2 menit sejak jeda, pesan.

### Cara kerja pengingat

Di Windows jalankan Mulai.bat dari folder hasil ekstraksi dengan Python 3.12. Buka http://127.0.0.1:8765 setelah server siap.

Form utama menggunakan konteks aktivitas. Ringkasan tim dari 1.000 responden gabungan menyebut Instagram 95% dan TikTok sekitar 98% terkait doomscrolling pada mahasiswa. Angka TikTok adalah perkiraan dari 2% aktivitas lain. Edukasi YouTube 20% dan Marketplace Facebook 15% tidak menentukan proporsi doomscrolling. Data mentah belum tersedia. Angka tersebut menentukan prioritas pengecekan saja, tanpa menjadi label pelatihan. Pekerja memakai aturan umum.

Saat tujuan belum jelas, ambang cek feed adalah 5 menit untuk Instagram dan TikTok mahasiswa, 10 menit untuk feed lain. Angka waktu ini asumsi desain. Peringatan risiko memerlukan skor model ≥50%, pembukaan tanpa rencana dan scroll aktif pada feed setelah ambang. Konteks lain hanya memicu pertanyaan jika sinyal yang sama muncul setelah 10 menit. Tujuan yang dikonfirmasi mengesampingkan prediksi. Pengingat batas pribadi terpisah dari prediksi. Hitung durasi dari awal aktivitas saat ini. Input hingga 1.440 menit diterima, sedangkan fitur durasi model dibatasi 120 menit. Angka benchmark lama hanya mengevaluasi model sintetis. Batas menit opsional selalu berlaku saat input diperiksa. Tidak ada pemantauan tab lain, ponsel, atau timer pemakaian otomatis. Pada sesi sosial/video ≥15 menit yang memicu peringatan risiko, pengguna bisa memilih satu cek ulang setelah 30 detik, jeda dua menit, atau tutup. Cek ulang hanya menanyakan apakah pengguna masih scrolling. Timer jeda tidak mengubah mode fokus. Di Colab sel terakhir sudah mandiri dan hanya menjalankan simulasi.

### Data lapangan untuk cek ulang

Sumber CC0 [Meinhardt, Dragic, Colley, Lukoff & Rukzio (2026), Can't Stop, IMWUT](https://doi.org/10.1145/3831979). Unduh [main_data.csv](https://github.com/luca-maxim/Cant_Stop/blob/9e41623df8c4d24f9aecef99f4545c16e9222d73/Study%20Data/data/main_data.csv) ke private/ dan jalankan `python validate_field.py private/main_data.csv`. Analisis ini dibuat untuk DeepFocus. File pilot tidak ditambahkan karena sebagian besar waktu kejadian beririsan. Data per peserta tidak disalin ke repo.

Dari 1.611 observasi utama, pilih peserta yang mengalami ketiga jenis intervensi (104 orang, 1.318 kejadian). Fokus pada 456 pop-up setelah 15 menit scrolling. Pertahankan respons panjang karena targetnya waktu sampai aplikasi ditutup ≥120 detik. Uji ambang 5–30 detik dengan 5 fold yang memisahkan peserta, pilih F1 tertinggi pada train. Seluruh fold memilih 30 detik, batas terlama yang diuji. Pada 137 kejadian aplikasi belum ditutup sebelum 30 detik, 103 bertahan setidaknya 120 detik. Ini mendukung pilihan waktu untuk mencoba cek ulang. Durasi 120 detik otomatis mencakup 30 detik sehingga recall sempurna pada perbandingan ini bersifat mekanis. Studi ini tidak menguji efektivitas pengingat kedua dan tidak menyediakan label kehilangan kendali. Pengguna web perlu meminta cek ulang secara eksplisit.

### Simulasi dan reproduksi

`python benchmark_scroll.py` membandingkan pengingat pada input identik tanpa batas pribadi. Log loss validasi menilai kualitas skor probabilitas dan memilih Logistic Regression dibanding Random Forest serta tebakan mayoritas. Demo tetap menggunakan 1.500 sesi sintetis, termasuk ketika model teks memakai --real. Pada 225 data uji internal akurasi 66,67%, macro-F1 0,661. Direct scoring dan alarm dengan ambang 50% menghasilkan keputusan sama kecuali seri. Sesi baru dari generator yang sama tetap sintetis.

| Konfigurasi | Akurasi 10.000 | Akurasi 50.000 | Precision 50.000 | Recall 50.000 | Alarm keliru 50.000 |
|---|---:|---:|---:|---:|---:|
| Random Forest 65% lama | 60,89% | 61,28% | 76,80% | 26,67% | 1.916 |
| Random Forest 50% | 64,87% | 65,33% | 64,40% | 60,69% | 7.981 |
| Logistic Regression 50% | 66,69% | 67,11% | 67,58% | 59,35% | 6.775 |

Tidak ada angka akurasi doomscrolling manusia dari simulasi ini. Skor tidak mengukur diagnosis atau isi berita. Sasaran perilaku yang dipakai ialah scrolling tanpa tujuan yang berlanjut melebihi niat pengguna.

### Personalisasi lokal

Gunakan satu instalasi per orang. Buka “Latih dengan sesi saya” dan nilai sesi nyata sebelum melihat skor. Catat sesi sesuai tujuan maupun kebablasan, satu kali per sesi. Persetujuan diperlukan setiap kali menyimpan. Lima fitur model, durasi asli, profil, platform, aktivitas dan label masuk tabel scroll_samples di focus.sqlite, tanpa isi halaman. Tanpa pilihan simpan, input scrolling tidak disimpan. Tombol hapus membersihkan contoh scrolling untuk seluruh profil lokal dan tidak menghapus log fokus. Jangan gunakan profil bersama.

Mulai 60 contoh, evaluasi model lokal terhadap 25% sesi terbaru, dengan sedikitnya 10 sampel tiap kelas di train dan 5 di validasi. Jika macro-F1 dan recall positif masing-masing ≥0,70, model dilatih ulang memakai semua contoh pribadi. Jika belum memenuhi syarat, aplikasi menampilkan status dan menggunakan demo sintetis. Ini syarat percobaan, bukan jaminan akurasi. Untuk laporan final gunakan sesi prospektif terpisah yang belum dipakai memilih model. Skor dan prediksi tidak pernah menjadi label otomatis.

### Arsip sebelum optimasi • 17 Desember 2026

Pada commit bbdc7bb, jalankan `python benchmark_context.py` untuk membandingkan model dan keputusan akhir pada sesi yang sama. Dari 50.000 sesi sintetis (seed 19643), ambil 24.946 sesi sosial/video. Pemetaan uji menganggap semua sesi sosial sebagai feed Instagram dan video sebagai Shorts, dengan tujuan belum diketahui dan tanpa batas waktu pribadi. Kedua profil diuji pada baris yang sama. Hanya tindakan risk dihitung sebagai alarm. Pertanyaan cek tujuan dihitung terpisah dan bisa mengganggu pengguna. Angka ini tidak mengukur kinerja pada manusia atau distribusi aplikasi sesungguhnya.

| Keputusan | Akurasi | Precision | Recall | Alarm keliru | Terlewat | Cek tujuan |
|---|---:|---:|---:|---:|---:|---:|
| Model sebelum aturan | 66,98% | 66,81% | 60,44% | 3.554 | 4.682 | 0 |
| Mahasiswa | 62,13% | 67,30% | 39,24% | 2.257 | 7.191 | 14.158 |
| Pekerja | 61,83% | 67,63% | 37,51% | 2.125 | 7.396 | 12.469 |

Uji ulang HTTP mode Belajar pada kasus simulasi lama menghasilkan 47/60 label pesan dan 50/60 label halaman benar. Seluruh 20 pesan urgen terkirim, termasuk lima yang tidak dikenali model sebagai urgen. Sebanyak 17/40 pesan nonurgen ikut terkirim. Set uji ini sudah pernah dipakai. Validasi lapangan tetap memerlukan label pengguna per sesi.
