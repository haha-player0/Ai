"""Synthetic challenge patterns for demo training only, never used as independent evidence."""
def extra(task):
    texts=[
        ['tolong panggil ambulans adik pingsan','login akun saya dibajak tolong blokir','evakuasi ada kebakaran di lantai bawah','tinggal 8 menit upload jawaban','please call back emergency','mic mati kami sedang menunggu'],
        ['enggak mendesak baca saat luang','besok review revisi biaya','tidak perlu buru buru cek rancangan','minggu depan pengumpulan esai','kalau sempat periksa anggaran','agenda koordinasi bulan depan'],
        ['klaim voucher sekarang juga','buruan beli kupon promo berakhir','diskon member cuma 5 menit','haha kiriman stiker baru','free shipping today','ada rekomendasi drama']
    ]
    pages=[
        ('example.edu',['machine learning course','pengantar basis data','digital textbook','teori ekonomi mikro','soal latihan ujian','university lectures']),
        ('example.team',['team workflow','project management','sprint backlog','shared spreadsheet','rapat divisi','kolaborasi kantor']),
        ('example.tv',['watch movie','season finale','live broadcast','streaming series','siaran badminton','episode drama korea']),
        ('example.social',['community timeline','for you feed','short video','kiriman komunitas','trending posts','beranda teman']),
        ('example.shop',['product catalog','shopping cart','buy now','beli kamera','katalog furnitur','pemesanan barang']),
        ('example.info',['weather forecast','public transport','transit map','customer help center','flight tracker','layanan konsumen'])
    ]
    for k,rows in enumerate(texts if task=='pesan' else [items for _,items in pages]):
        for j,text in enumerate(rows):
            # Rotate the same neutral hosts across classes.
            yield k,text,'' if task=='pesan' else pages[(j+k)%len(pages)][0]
