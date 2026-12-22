# DeepFocus 0.10 • Eksperimen neural, 22 Desember 2026

**Beta desktop untuk uji terbatas. Belum ada bukti 95% per fungsi di perangkat pengguna.** Semua pasangan memakai baris dan target identik. Hanya kelompok 318 judul halaman yang dikumpulkan baru setelah training. Uji lama, perbaikan integrasi dan analisis lanjutan merupakan diagnostik. Tidak ada peserta baru, pengiriman notifikasi OS, atau Android yang diuji.

## Dampak pada program

|Alur|Sampel|Sebelum|Sesudah|
|---|---:|---:|---:|
|Kategori ekstensi|318|182 benar|200 benar|
|Pengingat ekstensi|318|190 benar|219 benar|
|Pengingat keliru untuk belajar atau kerja|318 total|0|3|
|Kategori ekstensi|117|68 benar|77 benar|
|Pengingat ekstensi|117|89 benar|95 benar|
|Kategori Python dengan perlindungan|318|57,23%|60,38%|
|Keputusan Python dengan perlindungan|318|51,26%|56,60%|
|Blokir keliru untuk belajar atau kerja di Python|318 total|0|0|

Pengingat biner mode Belajar menargetkan tiga kategori distraksi dengan ambang skor 0,75. Keputusan Python mencakup tiga tindakan. Model Tanh terpilih dari validasi, walau ANN unggul di beberapa uji kategori. Ekstensi hanya memberi saran opsional. Python menolak blokir tambahan dan mendukung `python app.py --baseline`. Prior domain lama dipertahankan untuk situs yang sering terlihat di training setelah model murni turun dari 16/18 menjadi 15/18 pada kasus pengembangan. Pada kontrol 1.200 judul Wikipedia satu kelas kedua versi benar semua. Kontrol ini tidak mengukur kemampuan enam kelas. Bobot int8 diuji melalui Node dan Python pada 1.653 input termasuk kontrol, tanpa beda label neural atau selisih skor di atas 0,00001. Lihat nn_runtime.json. Pengujian ini tidak mencakup pembacaan halaman langsung.

## Perbandingan model

Angka dalam persen. Kolom perlindungan menggabungkan kandidat validasi dengan batasan keputusan lama. Angka mentah di bawah terpisah dari paket akhir di atas.

|Tugas dan kelompok|Awal|ANN|Deep|Tanh|Ensemble|Perlindungan|
|---|---:|---:|---:|---:|---:|---:|
| pesan primary 4327 model |69.68|73.49|72.78|73.72|74.12|71.62|
| pesan primary 4327 action |77.26|82.02|82.94|82.20|81.60|73.49|
| pesan primary 4327 urgent_held |87|119|118|126|100|47|
| pesan transfer 3471 model |58.28|62.17|57.82|61.05|60.73|57.39|
| pesan transfer 3471 action |63.70|70.76|71.42|70.30|67.65|55.17|
| pesan transfer 3471 urgent_held |30|45|42|55|40|20|
| halaman primary 117 model |58.12|67.52|58.97|65.81|64.96|64.10|
| halaman primary 117 action |64.10|75.21|70.09|78.63|75.21|70.94|
| halaman primary 117 productive_blocked |0|0|0|0|0|0|
| halaman fresh 318 model |57.23|65.41|62.89|62.89|64.15|60.38|
| halaman fresh 318 action |51.26|61.64|59.75|67.92|61.32|56.60|
| halaman fresh 318 productive_blocked |0|2|1|4|2|0|
| spam primary 1500 model |98.87|98.73|98.67|98.47|98.87|—|
|SMS Indonesia|96.21|96.48|96.39|96.74|96.56|—|
|Scroll 0 model|95.275|97.625|97.625|97.575|97.625|—|
|Scroll 0 action|95.150|97.450|97.475|97.425|97.475|—|
|Scroll 300000 model|93.875|96.925|96.925|96.900|96.925|—|
|Scroll 300000 action|93.750|96.800|96.800|96.775|96.800|—|
|Scroll symmetric_missing model|96.825|96.825|—|—|—|96.825|
|Scroll symmetric_missing action|96.675|96.675|—|—|—|96.675|

Baris urgent_held dan productive_blocked menunjukkan jumlah kesalahan, bukan persen. Model mengukur kategori atau deteksi. Action mengukur keputusan dibanding kebijakan mode Belajar berdasarkan label atau tindakan yang diharapkan di simulasi sensor.

## Alasan keputusan

- **Pesan dan notifikasi.** Forum pendidikan berbahasa Inggris memakai skor urgensi sebagai proksi. Korpus utama berisi 21.027 contoh latih dan 4.324 validasi. Ensemble terpilih menahan 100 dari 736 pesan mendesak dan 40 dari 298 pada forum kedua. Alternatif mempertahankan semua label Urgen lama mencapai 71,07% kategori dan 78,23% tindakan, dengan 65 tertahan. Pada forum kedua hasilnya 55,75% dan 60,93%, dengan 27 tertahan. Pertahankan versi lama di aplikasi karena risiko meningkat atau hasil transfer turun. Jalur lokal bahasa Indonesia tetap memakai model lama. Keputusan yang disimulasikan belum divalidasi oleh penerima. Popup hanya memeriksa pesan manual.
- **Halaman.** Dari 467 hasil pencarian, 318 judul di 46 domain lolos penyaringan domain lama, judul berulang dan konflik label. Dukungan per kelas 56, 73, 57, 41, 43, 48. Label dari kelompok kueri berpotensi bias. Interval bootstrap 95% per kelompok untuk perubahan kategori Tanh mentah sekitar −1,02 hingga +11,87 poin persentase. Kenaikan kategori belum meyakinkan. Simpan Tanh untuk beta terbatas. Perlu label tujuan dari pemilik sesi.
- **Spam.** Uji ulang 1.500 SMS UCI tidak meningkat. Lima fold grup templat pada 1.135 SMS Indonesia menghasilkan lebih sedikit pesan sah ditandai spam oleh Tanh (38 menjadi 19), tetapi spam lolos naik dari 5 ke 18. Pertahankan baseline. Spam hanya eksperimen pendukung.
- **Scrolling.** Masing-masing simulasi campuran memakai 2.000 sesi video dan 2.000 sesi foto. Metadata hilang hanya di video pada generator awal. ANN dapat mempelajari petunjuk itu. Saat kedua jenis feed sama-sama kehilangan metadata, ANN menghasilkan 122 alarm keliru dibanding nol dengan aturan dan tidak menaikkan akurasi. Pertahankan peringatan pada transisi keempat dan pembatasan pada keenam. Pada regresi terpisah aturan benar 28/28 saat sensor bersih, hanya 3/6 deteksi dan 2/6 tindakan saat sensor terganggu. Kegagalan mencakup Reels tak dikenali, foto dianggap Reels dan transisi keempat atau keenam hilang.

## Metode dan audit

TF-IDF kata dan karakter dipelajari di data latih. ANN memakai ReLU 64, Deep memakai ReLU 96 → 48 → 24, Tanh memakai 80 → 32. Ensemble menggabungkan keluaran model. Untuk halaman dan pesan, pemilihan berdasarkan 35% akurasi, 30% macro-F1 dan 35% akurasi tindakan dikurangi 35% laju kesalahan berdampak tinggi. Lihat neural.py untuk kalibrasi, pembobotan kelas dan ambang. Berkas nn_*.json memuat metrik per kelas, posisi kesalahan dan hasil lanjutan. nn_followup.json merekam uji tambahan sebelum fallback domain. nn_manifest.json mencatat SHA-256 input. Kueri dapat berubah hasilnya dan tidak menjamin replikasi persis. Korpus forum dan snapshot pencarian tidak disertakan dalam distribusi. Perintah berikut memerlukan input riset lokal yang sesuai untuk pelatihan ulang.

```sh
python neural.py pesan halaman spam
python nn_benchmark.py pesan halaman spam
python nn_extra.py
python export_neural.py
python nn_followup.py
python nn_runtime.py
python evaluate.py
python benchmark_context.py
python -m unittest
```

Sebelum rilis, kunci versi lalu uji peserta baru dengan persetujuan, pisahkan berdasarkan peserta dan waktu, catat tujuan sebelum prediksi, urgensi serta keputusan dari penerima, dan cocokkan perpindahan feed aktual dengan peristiwa yang terbaca. Laporkan kesalahan kritis dan interval per peserta untuk setiap fungsi. Jangan pakai kembali kelompok final untuk tuning.
