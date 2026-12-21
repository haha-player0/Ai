"""Post-freeze synthetic stress cases. Never use for training or model selection."""
from deepfocus import U,P,N
CASES={
 U:[
 'OB blok C jatuh dari tangga, panggil petugas medis',
 'Password email barusan diganti orang, bantu pulihkan akses',
 'Bus study tour berangkat 3 mnt lg kamu di mana?',
 'Please unmute, the examiner is waiting for your answer',
 'Air dari plafon masuk ke lab komputer, putuskan listrik sekarang',
 'Pembicara utama batal, lu bisa gantiin dalam lima menit?',
 'Sidang dimajukan, penguji udah di ruangan',
 'Tolong cek adik, dia nggak responsif',
 'Ruang ujian pindah ke B302, langsung ke sana ya',
 'Pesanan katering salah alamat, kurir mau pergi'],
 P:[
 'Besok ingat bawa kartu mahasiswa yang asli ya',
 'No rush, please look at my slides this weekend',
 'Kita bahas risiko kebakaran pas sosialisasi Jumat depan',
 'Ada revisi halaman pengesahan, bisa dibetulin lusa',
 'Tautan rubrik sudah ada di LMS untuk semester depan',
 'Batas submit diundur dua minggu, tenang aja',
 'Boleh cek rencana alokasi dana kalau longgar?',
 'Folder dokumentasi kegiatan bulan lalu sudah lengkap',
 'Tolong siapkan transkrip buat pendaftaran bulan depan',
 'Ini bukan keadaan darurat, nanti aja bacanya'],
 N:[
 'Kesempatan terakhir tukar miles sebelum tengah malam',
 'Hot deals cuma sampai jam 9, tap buat klaim',
 'Liat kucing oren ini deh ngakak',
 'Ada episode baru di daftar tontonan kamu',
 'Dapetin bonus koin buat pengguna baru',
 'Sekarang saatnya upgrade paket data termurah',
 'Temanmu baru menambahkan cerita',
 'Rekomendasi buat kamu hari ini, koleksi sneakers',
 'Beli dua dapat tiga sampai stok habis',
 'Peringkat permainanmu turun, kembali ke arena']
}

# Public title/domain convenience sample. Spotify help is a service page.
# The social profile's name and handle were replaced prior to inference.
PAGES=[
 [
  0,
  "Differential Calculus | Khan Academy",
  "www.khanacademy.org"
 ],
 [
  0,
  "Jelajah Kelas | Dicoding",
  "www.dicoding.com"
 ],
 [
  0,
  "Safe computing | OpenLearn - Open University",
  "www.open.edu"
 ],
 [
  1,
  "How to structure projects in Asana | Help Center",
  "help.asana.com"
 ],
 [
  1,
  "Create a Slack workspace | Slack",
  "slack.com"
 ],
 [
  1,
  "Task databases & sprints in Notion | Notion Help",
  "www.notion.com"
 ],
 [
  2,
  "Trending Indonesian Dramas in Indonesia - ViuScene",
  "www.viu.com"
 ],
 [
  2,
  "Watch Action & Adventure movies and TV shows | Prime Video",
  "www.primevideo.com"
 ],
 [
  5,
  "Find playlists on Spotify - Spotify",
  "support.spotify.com"
 ],
 [
  3,
  "New to r/indonesia? Here’s a mini dictionary + directory of Indonesia-related subreddits 🇮🇩",
  "www.reddit.com"
 ],
 [
  3,
  "ClipTalk ID - YouTube",
  "www.youtube.com"
 ],
 [
  3,
  "Profil pengguna — Bluesky",
  "bsky.app"
 ],
 [
  4,
  "Skincare | Sephora Indonesia",
  "www.sephora.co.id"
 ],
 [
  4,
  "Smartphone Sesuai Kebutuhanmu",
  "erafone.com"
 ],
 [
  4,
  "Sepatu Lari Pria Cushion 500 - Navy",
  "www.decathlon.co.id"
 ],
 [
  5,
  "Transjakarta || Rute",
  "www.transjakarta.co.id"
 ],
 [
  5,
  "EMS Tracking | PT. Pos Indonesia (Persero)",
  "ems.posindonesia.co.id"
 ],
 [
  5,
  "Jakarta",
  "www.jakarta.go.id"
 ]
]

# New routing scenarios after the immediate-change safeguard was frozen.
ROUTING={
 U:['Gerbang kampus ditutup, lewat gerbang barat sekarang sebelum ujian',
    'Link sesi interview yang lama rusak, masuk pakai undangan baru sekarang',
    'Listrik kos korslet dan ada asap di lorong',
    'Tolong ke resepsionis, anakmu jatuh dan perlu dibawa ke dokter',
    'Cek transaksi kartu ini, ada penarikan yang tidak saya kenali',
    'We start in two minutes and your camera is still off',
    'Dua menit lagi akses unggahan dikunci nih',
    'Presentasi dialihkan ke ruang 207, segera merapat'],
 P:['Minggu depan kita latihan simulasi gempa',
    'Materi sertifikasi bulan depan sudah bisa diunduh',
    'Tolong unggah struk perjalanan saat ada waktu',
    'Seminar diundur sampai bulan depan',
    'Berkas untuk audit bulan depan ada di drive',
    'Jangan lupa cek hasil praktikum pekan depan',
    'Undangan pelatihan pertolongan pertama untuk bulan depan',
    'Please check the design proposal next Monday'],
 N:['Weekend ini ada voucher menginap spesial',
    'Jangan lewatkan hadiah login harianmu',
    'Keranjang kamu kangen, checkout yuk',
    'Lima teman menyukai foto profil baru kamu',
    'Main bareng lagi malam ini yuk',
    'Member baru dapat bonus saldo sampai 50 ribu',
    'Upgrade sekarang dan nikmati diskon spesial',
    'Playlist mingguan sudah siap diputar']}
