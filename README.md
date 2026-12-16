# Attention Fragmentation

[Demo di Google Colab](https://colab.research.google.com/github/haha-player0/Ai/blob/main/Attention_Fragmentation.ipynb) · COMP6056001

## Cara mencoba

1. Buka notebook dan pilih Runtime → Run all. Untuk menghindari perubahan pada salinan tim, gunakan File → Save a copy in Drive.
2. Di bagian 4, jalankan “Simulasi pesan masuk” dengan pesan bawaan. Lalu coba “flash sale mulai sekarang” dari commercial. Ulangi dengan mode fokus mati dan lihat perubahan tindakan. Hanya gunakan pesan fiktif.
3. Di “Simulasi sesi scrolling”, bandingkan pengaturan awal dengan 2 menit, 1 scroll per menit, tanpa_rencana mati, 2 menit sejak jeda, dan messaging. Jalankan ulang sel setelah mengubah nilai.
4. Lihat tabel di bagian 5. Output CSV dan model disimpan sementara di focus_pilot_outputs. Unduh sebelum runtime berakhir.

## Hasil pilot sintetis

| Tugas | Pilihan berdasarkan macro F1 validasi | Akurasi uji | Macro F1 uji |
| --- | --- | ---: | ---: |
| Deteksi scrolling | Random Forest | 63,56% | 0,633 |
| Prioritas pesan | Logistic Regression | 90,28% | 0,900 |

Model dibandingkan dengan prediksi kelas mayoritas. Data sesi dibagi secara stratifikasi. Pola kalimat pesan dipisah antar set. Dalam simulasi semua pesan uji saat fokus aktif, 2 dari 48 pesan mendesak tertunda dan 26 dari 96 pesan lain tetap muncul. Variasi pesan berbagi pola, sehingga sampel tidak independen. Angka ini belum mengukur dampak pada manusia.

## Batasan dan pengembangan

Demo memproses input manual. Tidak membaca HP, memblokir aplikasi, atau mengirim pesan. Sebelum uji pengguna, kumpulkan contoh sukarela tanpa identitas, minta label terpisah dari prediksi, pisahkan peserta dan sumber pesan antar set, lalu pilih ambang pada data validasi berdasarkan biaya pesan mendesak yang tertunda. Uji ulang dengan data baru. Hindari menyimpan isi percakapan asli di Git atau Colab bersama.
