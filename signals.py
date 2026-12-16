"""Indonesian semantic features. These cues are development hypotheses, never labels."""
import re

GROUPS = {
    'academic': 'materi jurnal tutorial kuliah belajar modul ilmiah praktikum referensi lecture course kuliah screencast penjelasan beasiswa ujian skripsi disertasi pembelajaran workshop aljabar exercises textbook education calculus learning lectures',
    'office': 'dokumen proyek tim rapat spreadsheet editor kantor kerja email sprint backlog meeting standup roadmap invoice klien dasbor laporan projects management sprints workflow',
    'media': 'film serial episode trailer nonton stream konser lagu siaran drama pertandingan bioskop musik playlist movie sinetron soundtrack movies watch series broadcast',
    'feed': 'feed reels shorts beranda postingan linimasa fyp linimasa story stories viral foryou timeline posts subreddit',
    'store': 'beli belanja checkout toko keranjang katalog diskon harga lokapasar lelang marketplace grosir cicilan pre order',
    'utility': 'cuaca peta resep kereta bus prakiraan penerbangan rute layanan resi keberangkatan pengiriman lalu lintas transit navigasi help weather map tracker',
    'campaign': 'promo flash sale cashback voucher kupon hadiah diskon reward undian shopping giveaway gratis ongkir potongan berhadiah',
    'social': 'lucu meme wkwk ngakak like follow yuk game nongkrong lucunya mabar reels',
    'planning': 'jadwal draft agenda tugas revisi makalah undangan laporan pengumuman proposal dosen praktikum ujian kelas modul rubrik seminar nilai',
    'later': 'nanti besok lusa minggu bulan sempat luang kapan kapanpun',
    'critical': 'darurat segera urgent mendesak secepatnya buruan cepat sekarang asap cepetan emergensi urgentnya kecelakaan terluka',
    'live': 'dimulai mulai menunggu nunggu berlangsung giliran terkunci dikunci mati terputus tertinggal ketinggalan kebakaran',
}
SETS={key:set(items.split()) for key,items in GROUPS.items()}

def enrich(s):
    tags={k for k,v in SETS.items() if v.intersection(s.split())}
    if re.search(r'\b(tidak|bukan|belum|jangan|ga|nggak|gak) (terlalu )?(urgent|mendesak|darurat|perlu buru|usah buru)\b',s):
        tags.discard('critical')
        tags.add('later')
    if re.search(r'\b(angka (menit|detik|mnt|menitlagi)|sebentar lagi|last call|bentar lagi)\b',s):
        tags.add('critical')
    if 'campaign' in tags:
        tags.discard('critical')
    return s+' '+ ' '.join('cue'+k for k in sorted(tags))

def safeguard(text):
    # Do not let promotion-like words suppress concrete safety or incident signals.
    return bool(re.search(r'\b(igd|ambulans|kecelakaan|sesak|pingsan|kebakaran|dibajak|terkunci|pendarahan|terjebak|kritis|terluka)\b',text))


def immediate_change(text):
    event=r'\b(ujian|kelas|sidang|rapat|tes|presentasi|exam|meeting|interview|wawancara|penerbangan)\b'
    change=r'\b(pindah|dipindah(?:kan)?|berubah|dimajukan|moved|changed|ganti|dibatalkan)\b'
    now=r'\b(langsung|sudah|udah|sekarang|segera|now|already|skrg|menit|minutes|mnt)\b'
    return bool(re.search(event,text) and re.search(change,text) and re.search(now,text))
