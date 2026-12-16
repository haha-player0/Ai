# DeepFocus • Catatan eksperimen 17 Desember 2026

**Status tertahan.** Belum tersedia pengujian lapangan berlabel untuk satu pun dari tiga fungsi. Jangan merge ke main. Target 95% berlaku terpisah pada klasifikasi dan tindakan yang dipertahankan. Periksa juga kelas minoritas, dampak kesalahan, interval ketidakpastian dan keterwakilan. Tidak ada fitur yang dihapus. Tidak ada data pribadi yang disertakan.

## Audit data

- Setiap tugas teks memiliki 180 contoh sintetis unik setelah normalisasi, 60 grup templat, kelas seimbang buatan. Proporsi ini tidak menunjukkan prevalensi di kampus. Pembagian grup 126/27/27 menggunakan seed 42. Tiga variasi setiap templat tetap bersama. Lima fold training memilih parameter. Validasi dan tes internal demo telah sering dilihat dan hanya berguna untuk regresi. Domain yang sama dapat muncul lintas grup.
- Tambahan 18 pesan dan 36 halaman sintetis di edge.py masuk fit demo setelah CV. Skrip memeriksa tumpang tindih teks ternormalisasi dengan data utama. Kode semantik di signals.py dan pilihan model demo dipengaruhi hasil eksplorasi. Hasil demo tidak boleh dipakai sebagai bukti generalisasi.
- Set tambahan lama berisi 60 pesan dan 60 halaman tanpa duplikat persis. Tidak ada input ternormalisasi identik dengan training awal. Label dari satu penyusun. Kesalahan pada set ini dipakai merancang fitur sehingga seluruh set berstatus pengembangan.
- Data SMS Indonesia memiliki 1.143 baris, satu duplikat mentah, 1.135 input unik setelah normalisasi dan tanpa konflik kategori sumber. Lembar kerja lokal dibersihkan dari delapan pengulangan dan 574 label urgensi hasil pemetaan otomatis. Sumber asli dipertahankan. Ketiga kelas asal 569/335/239 tidak mengukur urgensi. Tidak ada SMS ini dalam training atau pengujian akurasi. Kamus privat memiliki 4.205 entri slang unik, belum diperiksa secara semantik. Demo hanya memakai kamus mini.
- Semua 334 kombinasi peserta dan waktu di pilot ditemukan di data utama Can't Stop. Pilot tidak digabung. Ada lima pengulangan kunci waktu di data utama tetapi tidak ada baris identik. Tidak cukup bukti untuk menghapus kejadian berbeda. Analisis lama 104 peserta dan 456 pop-up hanya mengukur kelanjutan penggunaan. Durasi respons, keselarasan tujuan dan identitas platform tidak otomatis menjadi label kehilangan kendali.
- Ringkasan 1.000 responden tidak memuat observasi individu. Tidak dibentuk menjadi 1.000 baris. Tidak ada bukti proporsi pekerja. Angka mahasiswa hanya memotivasi urutan cek.

## Riwayat percobaan teks

| Putaran | Resep | Pesan benar /60 | Halaman benar /60 |
|---|---|---:|---:|
| bbdc7bb | TF-IDF dan fitur waktu |47|50|
| A | Logistic regression C=5 dengan isyarat semantik |56|56|
| A | Linear SVM C=1 dengan isyarat semantik |57|56|
| A | Multinomial NB alpha=0,2 dengan isyarat semantik |53|58|
| B | Pengulangan isyarat tiga kali dan NB alpha=0,2 |59|57|
| C | Augmentasi dan isyarat bilingual, LR C=5 pesan, NB alpha=1 halaman |58|58|

B salah mengenali satu pesan mendesak. C mengenali 20/20 pada set yang sudah dilihat. Mode Belajar mengirim 6 dari 40 pesan nonurgen dan memutuskan 60/60 tindakan halaman sesuai kebijakan rujukan. Ketepatan tindakan tidak sama dengan ketepatan label. Penyetelan model demo terpisah dari seleksi model --real. Skor belum dikalibrasi. Semua skor 95% atau lebih di set ini merupakan hasil pengembangan.

## Uji tantangan setelah pemilihan resep

Jalankan `python evaluate.py`. File results/challenge.json dan results/routing.json memuat kelas, confusion matrix, precision, recall, F1, FPR dan FNR. Baris adalah aktual. Prediksi tidak dikenal dihitung salah. Nilai kosong berarti penyebut nol. Kelas positif pesan adalah Urgen untuk model dan Kirim untuk keputusan.

| Data | Akurasi label | Macro precision / recall / F1 | Keputusan Belajar |
|---|---:|---:|---:|
| 30 pesan sintetis baru |23/30|77,88 / 76,67 / 77,13%|22/30 sebelum perlindungan, 23/30 sesudah|
| 18 halaman publik baru |10/18|66,67 / 55,56 / 57,96%|11/18|
| 24 pesan sintetis lanjutan |22/24|92,13 / 91,67 / 91,65%|23/24|

Pada 30 pesan, 3/10 urgen salah klasifikasi dan 4/20 nonurgen salah dianggap urgen. Satu perubahan ruang ujian sempat ditahan. Aturan gabungan acara, perubahan dan waktu segera mengatasi kasus itu. Setelah revisi, 7/20 nonurgen ikut terkirim. Set ini kini untuk regresi. Pada 24 kasus lanjutan, 8/8 urgen lolos dan 1/16 nonurgen ikut masuk. Hanya 7/8 urgen dikenali oleh model. Sampel kecil dengan satu penyusun tidak mewakili penggunaan harian.

Judul dan domain publik di challenge.py diambil dari hasil pencarian terarah per kategori, bukan riwayat browser pengguna. Nama profil sosial diganti. Label menurut penilai tunggal, termasuk dokumentasi alat kantor sebagai pekerjaan dan bantuan layanan musik sebagai lainnya. Batas kategori dapat ambigu. Tidak ada halaman pendidikan/kerja yang diblokir dari enam kasus, tetapi empat dari delapan halaman yang menurut aturan seharusnya diblokir diizinkan. Sebelumnya set eksplorasi terpisah berisi 18 judul memberi 13 benar sebelum dan 18 setelah perluasan kosakata. Penurunan ke 10/18 di judul baru menunjukkan keterbatasan generalisasi.

## Scrolling

Model logistic regression dipilih berdasarkan log loss validasi dibanding random forest dan mayoritas. Label memiliki komponen acak. Generator hanya menguji rekonstruksi simulasi. Keputusan memakai aktivitas saat ini, tujuan tidak diketahui dan tanpa batas waktu. Konfirmasi pengguna tidak menjadi input evaluasi. Sesi sosial dipetakan ke feed Instagram dan sesi video ke Shorts. Dua profil memakai sesi yang sama. Tujuan awal terencana tidak menjamin pengguna tetap fokus. Untuk feed dengan scroll aktif, kandidat baru memungkinkan alarm walaupun pembukaan terencana jika skor mencapai 0,60. Skor 0,50 tetap berlaku untuk pembukaan tanpa rencana. Durasi minimal mengikuti profil.

Eksplorasi enam ambang untuk pembukaan terencana pada validasi dan simulasi tambahan seed 391. Di subset sosial/video seed 391, akurasi/FPR/recall berturut-turut 67,8/24,0/58,6% pada 0,50 dan 66,5/20,0/51,5% pada 0,60 serta 65,6/17,8/47,1% pada 0,70. Pilihan 0,60 adalah kompromi eksperimen, bukan ambang klinis. Pada replay seed 19643 mahasiswa, akurasi naik 62,13 → 65,90%, recall 39,24 → 51,48%, sedangkan alarm keliru naik 2.257 → 2.763. Cek tujuan turun dari 14.158 menjadi 3.978. Jangan menyamakan pertanyaan dengan alarm.

Jalankan `python benchmark_frozen.py` untuk seed 741901 yang baru dipakai setelah pemilihan ambang. Lihat results/frozen.json. Tabel memakai kelas positif kebablasan. Simulasi ini tidak mengukur akurasi manusia.

| Pengujian | n | Akurasi | Precision | Recall | F1 | FPR | FNR |
|---|---:|---:|---:|---:|---:|---:|---:|
| Model dasar |50000|66,28|67,14|58,47|62,51|26,49|41,53|
| Alarm mahasiswa |24783|65,22|68,72|51,19|58,68|21,71|48,81|
| Alarm pekerja |24783|64,87|69,02|49,27|57,50|20,60|50,73|

## Protokol lapangan untuk model bawaan beku

1. Jalankan `python field.py init`. Simpan data nyata anonim dengan izin di private/field. Gunakan kode peserta dan grup templat yang terpisah dari pengembangan dan dari periode sebelumnya. Siapkan development_ids.txt di sana berisi satu kode peserta atau grup pengembangan per baris. Jika benar-benar tidak ada pengguna untuk pengembangan, gunakan berkas kosong. Audit parafrasa dan tumpang tindih lintas sumber secara manual. Jangan membuang kasus sulit atau mengulang uji untuk memperbaiki nilai.
2. Rekrut mahasiswa dan pekerja, ambil sampel berurutan termasuk sesi tanpa peringatan dan sesi produktif panjang. Tetapkan periode, strata, ukuran sampel dan rencana analisis sebelum melihat hasil. Laporkan kehilangan data dan kondisi yang tidak dapat dinilai. Anonimkan teks dan nama kontak. Simpan hanya host publik. Jangan mengirim CSV pribadi ke Git atau Colab.
3. Untuk pesan dan halaman, dua penilai independen mengisi label_a dan label_b tanpa melihat prediksi. Rekonsiliasi ke final memakai konteks pengguna. Gunakan ejaan kelas dari deepfocus.LABELS dan mode dari MODES. expected adalah keputusan yang dinilai pengguna secara terpisah, Kirim/Tahan atau Izinkan/Blokir/Peringatkan. priority, call dan consent memakai 0/1. Untuk scrolling, group adalah kode sesi. Gunakan profile student/worker, platform dan activity dari activity.CATALOG, duration dan since_break dalam menit, speed dalam scroll per menit, unplanned 0/1. Pemilik sesi menilai lost atau aligned sebelum melihat skor. Catat ketidakpastian terpisah untuk audit, jangan isikan jawaban yang ditebak.
4. Bekukan kode dan sumber label. Jalankan sekali per kohort `python field.py pesan`, `python field.py halaman`, `python field.py scroll`. Hasil disimpan lokal beserta hash sumber dan data. Skrip menolak hasil yang sudah ada. Ia memeriksa izin, kelas, grup dalam daftar pengembangan, duplikat dan kesepakatan anotator untuk teks. Hasil memuat interval bootstrap 95% per peserta (2.000 pengambilan ulang). Interval untuk sedikit peserta atau hasil sempurna dapat menggelembungkan keyakinan. Tinjau jumlah peserta dan batas ketidakpastian secara mandiri. Jalur ini menguji demo beku, bukan personalisasi atau model --real.
5. Setiap perubahan setelah melihat hasil membutuhkan kohort baru. Periksa secara terpisah alarm keliru, pesan urgen tertahan, halaman produktif diblokir, proporsi cek tujuan, kelas dan subkelompok. Personalisasi perlu urutan waktu prospektif terpisah. Tidak ada persetujuan rilis otomatis.

## Acuan

- [Meinhardt dkk. — Can't Stop](https://doi.org/10.1145/3831979) untuk membedakan respons intervensi dan niat.
- [Weber dkk. — Annotif](https://alexandra-voit.de/fileadmin/papers/a24-weber.pdf) untuk rancangan anotasi notifikasi yang menjaga privasi.
- [scikit-learn — Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html) untuk pemisahan transformasi, training dan evaluasi.
