# Audit data publik · 22 Desember 2026

**Belum lolos rilis.** Data publik memberi jawaban tentang spam dan satu kategori referensi. Belum tersedia label urgensi penerima, mode atau pilihan intervensi yang diinginkan. Prediksi kedua varian DeepFocus tidak digunakan sebagai label. Tidak ada perubahan filter aktif.

## Sampel di arsip lokal

- private/messages_1500.csv berisi 1.500 SMS uji, termasuk 1.346 nonspam dan 154 spam. private/sms_development.csv berisi 2.895 contoh training dan 700 validasi. Dua file punya ID berbeda dan tidak tumpang tindih.
- private/visits_1200.csv berisi 1.200 judul berbeda dari 1.200 ID pengunjung tersamarkan berbeda. Satu ID berbasis IP dapat mewakili lebih dari satu orang atau sebaliknya. Hanya judul perantara yang diklik saat menyelesaikan tugas navigasi dicatat. Domain en.wikipedia.org merupakan pendekatan untuk menguji fitur domain. Peserta bermain di Wikispeedia.
- Data baris tidak dikirim ke GitHub. Teks sudah disaring untuk pola nomor panjang, tautan dan alamat email. Nama dan konteks personal mungkin masih ada. Jangan publikasikan atau unggah ke layanan lain. Tanda petik awal untuk keamanan spreadsheet dibalik oleh pembaca lokal.

## Sumber dan proses

1. Almeida, T. dan Hidalgo, J. (2011). [SMS Spam Collection](https://doi.org/10.24432/C5CC84), UCI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Diadaptasi dari [salinan publik](https://github.com/veermshah/cs6350-sms-spam-dataset) berkas SMSSpamCollection dengan blob 02462fc99afb936b869333c27668d872b252c811. Sebanyak 5.574 SMS menjadi 5.095 setelah normalisasi dan deduplikasi. Kelompok templat memakai komponen terhubung kemiripan kosinus n-gram karakter minimal 0,78. Pemisahan dilakukan tanpa label dan tanpa melihat hasil. Penulis tidak tersedia sehingga independensi per orang tidak diketahui. Proporsi spam berbeda pada tiap bagian.
2. [Wikispeedia](https://snap.stanford.edu/data/wikispeedia.html), West & Leskovec (WWW 2012), Human Wayfinding in Information Networks. West, Pineau & Precup (IJCAI 2009), Wikispeedia. Dari [salinan paths_finished.tsv](https://github.com/itsAnas7/PageRank/blob/main/data/paths_finished.tsv) blob 7a95930a354ac9447edca40533715d5f652bf475 diambil 12 blok berisi 500 baris mulai baris 1757 + 4276 × j untuk j dari 0 sampai 11. Simpan nomor baris di depan setiap rekaman dengan pemisah tab. Judul berasal dari tautan artikel, tanpa isi artikel, IP, waktu dan urutan individu. Tombol kembali, titik awal/tujuan, serta judul terdahulu dikeluarkan. Pencocokan bipartit menghasilkan 1.811 pasangan unik, lalu dipilih acak 1.200. Hanya jalur yang selesai terwakili. Sampling ini mengutamakan ragam judul, bukan estimasi frekuensi kunjungan.
3. Uji transfer tambahan memakai 1.135 [SMS Indonesia](https://www.kaggle.com/datasets/bobsteward/dataset-sms-spam-indonesia) yang telah disiapkan pada eksperimen sebelumnya. Promo dan penipuan digabung sebagai spam. Ini diagnostik eksploratif pada korpus lama. Data Indonesia tidak digabung dengan sampel publik baru di arsip.

## Hasil dan batasan

[Hasil terperinci](research_results.json) memuat 45 konfigurasi, interval, ID kesalahan dan perilaku kedua model. [Manifest](research_manifest.json) memuat checksum dan ukuran partisi.

- Deteksi spam tambahan memakai TF-IDF kata dan karakter serta SVM linear yang dipilih lewat macro-F1 validasi. Pada uji terpisah 1.483/1.500 benar (98,87%, interval bootstrap templat 98,33–99,34%). Baseline mayoritas 89,73%. Precision spam 95,36%, recall 93,51%, F1 94,43%, macro-F1 96,90%. Tujuh nonspam salah ditandai, sepuluh spam terlewat. Jalur ini tidak digunakan untuk menahan pesan.
- [Transfer](sms_transfer.json) dari bahasa Inggris ke Indonesia menghasilkan 50,93%. Lima fold berkelompok dengan data lokal memberi 96,12%, dengan tambahan data UCI 96,21%. Selisih satu prediksi benar belum membuktikan keunggulan. Pengelompokan berdasarkan templat tidak menjamin perbedaan pengirim.
- Filter utama mengirim 210 pesan, kandidat 515. Karena penerima tidak memberi label urgensi dan tindakan, akurasi kedua keputusan belum diketahui. Bahkan SMS nonspam dapat berisi obrolan santai.
- Recall referensi dengan domain mencapai 100% pada model awal dan 99,50% pada kandidat. Tanpa domain turun ke 22,75% dan 17,58%. Kandidat memblokir lima artikel terkait film dan istilah Watch. Karena semua sampel adalah referensi, prediktor konstan pun bisa memperoleh 100%. Belum ada bukti kinerja enam kelas atau relevansi terhadap tugas.
- Tetap butuh sampel lintas kategori, tujuan dan mode aktual, penilaian masing-masing penerima, serta kohort independen baru untuk keputusan rilis.

## Replikasi

Dari arsip lokal jalankan `python research_eval.py` untuk melatih model spam dan menjalankan audit tanpa jaringan. Skrip memeriksa checksum. Untuk rekonstruksi dari sumber gunakan `python respondent_data.py` dengan private/uci_sms.tsv, private/wikivisits.tsv dan dua snapshot judul lama web.json serta routes.json di private. Untuk transfer jalankan `python sms_transfer.py` jika private/sms.csv lokal tersedia. Jangan mengganti snapshot tanpa membedakan eksperimen.

Untuk anotasi eksploratif, dua penilai berbeda menjalankan `python rate_urgency.py A` dan `python rate_urgency.py B` secara terpisah. Penilai hanya membaca teks yang sudah disamarkan. Pilih Urgen jika menunggu hingga sesi berakhir berisiko nyata, Penting–tunda jika relevan namun dapat menunggu, Tidak penting untuk isi bernilai rendah, atau Konteks kurang. Jangan menebak. Gunakan q untuk menyimpan progres dan keluar. Periksa kesepakatan lewat `python rate_urgency.py review`, lalu `python rate_urgency.py score`. κ minimal 0,70. Konteks kurang tetap dihitung dalam penyebut. Penilaian ini tidak dapat menggantikan preferensi penerima.
