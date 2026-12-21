"""Local short-form intervention, one FeedSession per user. No content is recorded."""
import math

SHORTS = {'Instagram':'Reels','YouTube':'Shorts','TikTok':'For You','Facebook':'Reels',
          'Lainnya':'Feed video pendek'}
CATALOG = {
    'Instagram':['Melihat profil','Explore','Feed foto','Info lomba','Bisnis / promosi','Riset / berita','DM','Membuat konten'],
    'YouTube':['Kelas / tutorial','Video panjang lainnya','Pencarian'],
    'TikTok':['TikTok Shop','Membuat konten','Host live','Pencarian'],
    'Facebook':['Marketplace','Feed biasa','Grup / komunitas','Bisnis'],
    'Lainnya':['Pesan','Berita','Video panjang']
}
for platform,items in CATALOG.items():
    items.insert(0,SHORTS[platform])
    items.append('Belum diketahui')

WARNING_AT = 4
CONTINUED_MOVES = 2
LOCK_SECONDS = 120


def validate(data):
    p,a=data['platform'],data['activity']
    if p not in CATALOG or a not in CATALOG[p]:
        raise ValueError('Fitur tidak sesuai aplikasi')
    return a==SHORTS[p]


class FeedSession:
    """Each move is a settled user transition, identified by its ordered sequence."""
    def __init__(self):
        self.count=0
        self.until=0
        self.last_seq=0
        self.location=None
        self.current=None
        self.cursor=None

    def apply(self,data,now):
        short=validate(data)
        event=data['event']
        if event not in ('open','move','gesture','auto','stop','status'):
            raise ValueError('Event tidak dikenal')
        loc=(data['platform'],data['activity'])
        if event in ('move','auto','open'):
            item=data['item']
            seq=data['seq']
            if type(seq)!=int or seq<1 or not isinstance(item,str) or not 0<len(item)<=80:
                raise ValueError('Input event tidak valid')
        total=data.get('manual_total')
        if total is not None and (type(total)!=int or total<0):
            raise ValueError('Jumlah transisi tidak valid')
        if self.until and now>=self.until:
            self.cursor=None
            self.until=self.count=0
            self.current="restart"
            self.location=loc
        locked=now<self.until
        if event=='stop' and not locked:
            self.count=0
            self.current=self.location=self.cursor=None
        if not (short and locked) and event in ('move','auto','open') and seq>self.last_seq:
            gap=seq-self.last_seq
            self.last_seq=seq
            if event=='move' and short and self.location==loc and self.current is not None and item!=self.current:
                # Only a second observation can recover missing transitions.
                # The source counter excludes autoplay, duplicates and gestures.
                increment=1
                if self.cursor is not None and total is not None and 1<total-self.cursor<=gap:
                    increment=total-self.cursor
                self.count+=increment
                if self.count>=WARNING_AT+CONTINUED_MOVES:
                    self.until=now+LOCK_SECONDS
                    locked=True
            if not short and not locked:
                self.count=0
            self.cursor=total if short else None
            self.current=item
            self.location=loc
        positive=short and self.count>=WARNING_AT
        action='Restrict' if short and locked else 'Warn' if positive else 'Allow'
        return dict(action=action,doomscrolling=positive,count=self.count if short else 0,
                    remaining=math.ceil(self.until-now) if short and locked else 0,
                    seq=self.last_seq,item=self.current if loc==self.location else None)


def replay(platform,feature,events):
    """Compact event trace: m move, g gesture, a autoplay, d duplicate, s stop."""
    if not isinstance(events,str) or any(c not in 'mgads' for c in events):
        raise ValueError('Jejak event tidak valid')
    session=FeedSession()
    data=dict(platform=platform,activity=feature,event='open',item='0',seq=1)
    result=session.apply(data,0)
    for i,c in enumerate(events,2):
        event={'m':'move','g':'gesture','a':'auto','d':'move','s':'stop'}[c]
        item=session.current if c=='d' else str(i)
        if session.current is None and c in 'md':
            raise ValueError('Pisahkan sesi setelah berhenti')
        result=session.apply(dict(data,event=event,item=item,seq=i),0)
    return result
