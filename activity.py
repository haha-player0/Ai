"""Decision policy. Survey summaries are not individual training labels."""
CATALOG = {
    'Instagram': ['Feed / Reels / Explore', 'Info lomba', 'Bisnis / promosi', 'Riset / berita', 'Melihat profil', 'DM', 'Membuat konten'],
    'TikTok': ['For You', 'TikTok Shop', 'Membuat konten', 'Host live', 'Pencarian'],
    'YouTube': ['Shorts', 'Kelas / tutorial', 'Video panjang lainnya', 'Pencarian'],
    'Facebook': ['Feed / Reels', 'Marketplace', 'Grup / komunitas', 'Bisnis'],
    'Lainnya': ['Feed', 'Pesan', 'Berita', 'Video']
}
UNKNOWN = 'Belum diketahui'
for items in CATALOG.values():
    items.append(UNKNOWN)


def validate(data):
    platform = data['platform']
    activity = data['activity']
    if (activity not in CATALOG[platform] or data['profile'] not in ('student','worker')
            or data['intent'] not in ('unknown','aligned','lost')):
        raise ValueError('Konteks tidak sesuai')
    if platform == 'Lainnya':
        return {'Pesan':'messaging','Berita':'news','Video':'video'}.get(activity,'social')
    return 'video' if platform in ('YouTube','TikTok') else 'social'


def decide(data, result):
    validate(data)
    platform = data['platform']
    feed = data['activity'] == CATALOG[platform][0]
    early = data['profile']=='student' and platform in ('Instagram','TikTok')
    elapsed = data['duration']
    if data['intent']=='lost':
        action, advice = 'confirmed','Kamu merasa kebablasan. Mau jeda 2 menit?'
    elif result['limit_reached']:
        action, advice = 'limit','Batas waktumu tercapai. Mau jeda 2 menit?'
    elif data['intent']=='aligned':
        action, advice = 'continue','Aktivitas masih sesuai tujuan. Silakan lanjut.'
    elif feed and elapsed >= (5 if early else 10):
        if result['remind'] and (data['unplanned'] or result.get('score',0)>=.60) and data['speed'] > 0:
            action, advice = 'risk','Pola scroll berisiko kebablasan. Mau jeda?'
        elif result['remind'] or data['unplanned']:
            action, advice = 'check','Masih sesuai tujuan awal? Pilih jawaban untuk memperbarui saran.'
        else:
            action, advice = 'observe','Belum cukup bukti untuk memberi peringatan.'
    elif not feed and result['remind'] and data['unplanned'] and data['speed']>0 and elapsed>=10:
        action, advice = 'check','Tujuannya masih sama? Konfirmasi dulu sebelum mengambil jeda.'
    else:
        action, advice = 'observe','Belum cukup bukti untuk memberi peringatan.'
    return dict(result, action=action, advice=advice, remind=action in ('risk','confirmed','limit'),
                followup=result['followup'] if action=='risk' else 0)
