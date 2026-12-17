# Audit kandidat DeepFocus · 17 Desember 2026

**Keputusan rilis ditahan.** Belum ada observasi responden di tiga formulir lapangan. Model dasar dan kandidat dijalankan pada masukan yang sama. Skor forum dan situs mengukur kemampuan lintas sumber. Skor tindakan menggunakan kebijakan Belajar atas label acuan. Keduanya belum mengukur preferensi nyata pengguna.

## Perbandingan beku pada sumber tambahan

| Ukuran | Sebelumnya | Kandidat | Interval 95% kandidat |
|---|---:|---:|---:|
| Kelas pesan | 2.023/3.471 (58,28%) | 1.885/3.471 (54,31%) | 51,33–56,92% |
| Kirim atau tahan | 2.211/3.471 (63,70%) | 1.377/3.471 (39,67%) | 37,53–41,84% |
| Kelas halaman | 68/117 (58,12%) | 80/117 (68,38%) | 47,93–86,07% |
| Keputusan halaman | 75/117 (64,10%) | 76/117 (64,96%) | 40,77–84,10% |

[Audit hasil](transfer_test.json) memuat seluruh posisi kesalahan, matriks dengan baris aktual, precision, recall, F1, FPR dan FNR. Interval persentil memakai 2.000 bootstrap atas 3.299 kelompok awalan dan 16 situs. Kelompok forum tidak menjamin penulis berbeda. Sampel situs kecil dan bias terhadap halaman yang terindeks. Hasil lama pada [dataset berbeda](PUBLIC_DATA.md) tidak digunakan untuk menghitung kenaikan.

## Urgensi dan dampak terhadap fokus

- Data baru berasal dari [All_Courses_REDACTED_CODED.csv](https://github.com/pcla-code/forum-posts-urgency) dengan blob 65c2c6bbe33b743cf2df8b0e45d3a59b41d73eb2. Sebanyak 3.503 baris mencakup empat baris berkonflik dan 24 dengan awalan yang pernah muncul. Setelah penyaringan dan deduplikasi tersisa 3.471. Pemetaan ordinal lama tetap digunakan, yaitu skor minimal 5 sebagai Urgen dan 3 sampai kurang dari 5 sebagai Penting–tunda. Kebutuhan respons instruktur berbeda dari kebutuhan interupsi mahasiswa saat ini.
- Pada 21.027 contoh train dan 4.324 validasi, [eksperimen](redesign_validation.json) membandingkan NB, regresi logistik, SVM, pembobotan kelas, dua ukuran hashing, fitur pertanyaan, kesulitan, tenggat dan permintaan. Pemilihan memakai macro-F1 ditambah 0,35 kali recall Urgen hingga 0,90. Pada jalur Indonesia lima fold mempertahankan SVM awal. Fitur baru mengubah macro-F1 dari 89,19% menjadi 87,69% dan recall dari 90,41% menjadi 91,78%. Validasi ini melibatkan SMS berlabel sementara dan contoh sintetis.
- Pada jalur Inggris, menaikkan ambang penahanan dari 0,55 ke 0,70 mengejar recall pengiriman 95% pada validasi. Pada forum kedua, posting urgen tertahan turun dari 30 menjadi 14 dari 298. Posting lain yang lolos naik dari 1.230 menjadi 2.080 dari 3.173. Macro-F1 klasifikasi hanya 42,25%. Model kandidat tidak dijadikan default.
- [Eksperimen lanjutan](delivery_diagnostic.json) melatih keputusan biner langsung memakai TF-IDF kosakata hingga 75.000 fitur dan 108 kombinasi parameter. Pada 3.471 posting yang sudah diperiksa, pemilihan macro-F1 memberi akurasi 80,58% dengan 73 urgen tertahan. Pemilihan dengan prioritas keselamatan memberi 60,07% dan 17 tertahan. Eksperimen terpisah ini belum menyertakan pengaman aplikasi atau pengujian baru. Jangan menganggapnya akurasi final.

## Halaman dan relevansi

- [91 kueri](route_queries.json) menghasilkan 933 judul dan URL. Label mengikuti maksud kueri sehingga halaman bantuan, berita platform dan hasil di luar topik masih dapat salah label. URL dibuang bagian kueri dan fragmennya. Hanya segmen rute dalam daftar kata umum yang masuk fitur. Domain dan judul tetap dipakai. Situs lama dipisahkan dari uji baru, judul dinormalisasi, konflik dan duplikat dikarantina dari pengukuran. Tidak ada seleksi berdasarkan benar atau salahnya prediksi.
- Setelah pembersihan ada 338 contoh baru untuk train, 138 validasi, 117 uji. Validasi awal 97 halaman tidak mencakup feed sosial. Tujuh kueri tambahan menyediakan 41 contoh validasi bersih. Seleksi diulang untuk enam kelas. Situs dan judul uji diperiksa untuk audit sumber, sehingga set ini tidak boleh dipakai sebagai uji buta akhir. Tidak ada judul atau domain uji yang dipakai melatih model.
- SVM seimbang memakai judul, domain dan rute, dengan tambahan bobot 0,5 jika petunjuk rute tunggal tersedia. Macro-F1 eksternal naik dari 50,27% ke 62,64%. Tidak ada dari 63 halaman produktif diblokir. Dari 36 yang seharusnya diblokir, 27 lolos. Pengguna perlu menilai relevansi terhadap aktivitas secara terpisah dari kategori situs.

## Scrolling

[Simulasi](sensor_simulation.json) memakai 2.000 seed berpasangan dengan nol hingga sembilan perpindahan, peluang fitur hilang 10%, paket hilang 18% dan duplikasi 20% pada paket diterima. Parameter ini hanya asumsi uji ketahanan. Jumlah kumulatif lokal memulihkan perpindahan bila nomor urut meloncat. Pengiriman ulang satu kali memakai nomor yang sama dan mengasumsikan kehilangan kedua independen. Skor keputusan berubah dari 76,70% menjadi 92,00% lalu 95,00%. Akurasi deteksi akhir 95,25% dengan recall 92,02%. Sebanyak 95 sesi positif terlewat. Pada kontrol 2.000 sesi foto dengan peluang salah fitur 10%, 94 sesi salah diintervensi, termasuk 59 pembatasan. Simulasi ini menguji transport event. Pada enam kasus lama tanpa penghitung tambahan hasilnya tetap 3/6 deteksi dan 2/6 tindakan. Aplikasi belum membaca feed Android.

## Protokol berikutnya

Pertahankan tiga kelas pesan, enam kelas halaman dan tiga keputusan scrolling. Proposal membutuhkan sekitar 1.500 pesan serta 1.200 judul/domain responden, anotasi independen dan κ minimal 0,70. Catat keputusan yang diinginkan penerima sebelum melihat prediksi, termasuk pengirim prioritas, mode, tenggat, tujuan halaman, kejadian autoplay dan transisi yang benar-benar teramati. Hindari nama atau isi privat. Pisahkan peserta, grup, waktu, dan templat sebelum training. Kunci satu varian sebelum menjalankan field.py dengan atau tanpa --candidate. File hasil tidak ditimpa. Periksa setiap mode, kesalahan serius, ketidakpastian berkelompok dan waktu inferensi. Pemeriksaan tambahan batas bawah 95% adalah kriteria konservatif eksperimen ini. Kelulusan tetap perlu audit manusia, perangkat dan studi berpasangan. Tidak ada fitur proposal yang dihapus. Evaluasi pengguna dan klaim performa tetap menjadi bagian tugas yang belum terbukti.

## Replikasi dan referensi

Gunakan bahan awal di PUBLIC_DATA.md ditambah private/other.csv dan private/routes.json berisi title, url, dom, y serta split sesuai kueri. Hash masukan ada dalam transfer_test.json. Urutan hasil mesin pencari dapat berubah. Arsip tidak menyertakan teks mentah. Jalankan berurutan redesign.py, refine.py, select_model.py dan transfer.py di lingkungan penelitian. Jalankan delivery_study.py dan sensor_test.py untuk diagnostik. Untuk simulasi tanpa pelatihan cukup gunakan bobot tersimpan. Mode awal dan kandidat berbagi jalur Indonesia yang sama.

- [Mehrotra dkk., My Phone and Me](https://doi.org/10.1145/2858036.2858566) membahas penerimaan notifikasi menurut konteks pengguna dan pengirim.
- [Towards Generalizable Detection of Urgency of Discussion Forum Posts](https://arxiv.org/abs/2307.07614) membahas generalisasi lintas konteks pembelajaran.
- [IndoNLU](https://github.com/IndoNLP/indonlu) menyediakan kandidat pretrained untuk studi berikutnya. Lingkungan ini tidak memiliki bobot, PyTorch, atau Transformers dan akses unduh langsung gagal. Tidak ada klaim hasil IndoBERT.
