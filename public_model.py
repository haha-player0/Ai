"""Portable text model. Only quantized numeric parameters and public host counts travel."""
from context_features import augment,route_hint
import base64
import zlib
import re
import json
from pathlib import Path
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.preprocessing import normalize

# Use disjoint namespaces so character hashes never collide with word hashes.
def encoded(texts,width):
    word=HashingVectorizer(n_features=width,alternate_sign=False,ngram_range=(1,2),norm=None)
    char=HashingVectorizer(n_features=width,alternate_sign=False,ngram_range=(3,5),analyzer='char_wb',norm=None)
    X=hstack([word.transform(texts),char.transform(texts)],format='csr')
    X.data=np.log1p(X.data)
    return X


def transform(X,idf):
    n=X.shape[1]//2
    Z=X.multiply(idf).tocsr()
    return hstack([normalize(Z[:,:n]),normalize(Z[:,n:])*.65],format='csr')


def pack(a):
    a=np.asarray(a)
    scale=max(abs(a).max()/127,1e-10)
    return [a.shape,float(scale),base64.b64encode(zlib.compress(np.rint(a/scale).astype('i1').tobytes(),9)).decode()]


def unpack(data):
    shape,scale,code=data
    return np.frombuffer(zlib.decompress(base64.b64decode(code)),dtype='i1').reshape(shape)*scale


def representation(text,domain,clean_fn,lex,enrich_fn):
    body=clean_fn(text,lex)
    enriched=enrich_fn(body)
    concepts=enriched[len(body):].strip()
    hostwords=' '.join(t for t in domain.split('.') if t not in {'id','co','org','net','com','www','app','io'})
    return ' '.join([body,concepts,concepts,hostwords]).strip()


class PublicModel:
    def __init__(self,spec,labels):
        self.hold_at=spec.get('hold_at',.55)
        self.labels=labels
        self.style=spec.get('style','base')
        self.path_strength=spec.get('path_strength',0)
        self.width=spec['width']
        self.idf=unpack(spec['idf'])
        self.coef=unpack(spec['coef'])
        self.bias=np.array(spec['bias'])
        self.temp=spec['temp']
        self.hosts=spec['hosts']
        self.cutoff=spec['cutoff']
        self.strength=spec['strength']
        self.kind=spec['kind']
        self.intent=spec.get('intent',0)

    def probabilities(self,texts,domains):
        X=transform(encoded(texts,self.width),self.idf)
        z=(X@self.coef.T+self.bias)/self.temp
        z=np.exp(z-z.max(axis=1,keepdims=True))
        z/=z.sum(axis=1,keepdims=True)
        for i,h in enumerate(domains):
            if h in self.hosts and h not in ('youtube.com','facebook.com','instagram.com','tiktok.com'):
                freq=np.array(self.hosts[h])
                if freq.sum()>=3:
                    z[i]=(z[i]+self.strength*freq/freq.sum())/(1+self.strength)
        return z

# High-cost alerts override the label, retaining the statistical score for that class.
def incident(x):
    if re.search(r'\b(simulasi|latihan|risiko|pencegahan|bukan keadaan darurat|tidak mendesak)\b',x):
        return False
    if re.search(r'\b(ambulans|pingsan|sesak|terjebak|pendarahan|kecelakaan|dibajak|igd|petugas medis|kritis|terluka)\b',x):
        return True
    if re.search(r'\b(akun|password|sandi|rekening|kartu|transaksi|penarikan)\b',x) and re.search(
            r'\b(tidak (saya |aku )?(kenal[i]?|lakukan|minta)|mencurigakan|diganti orang|tanpa izin)\b',x):
        return True
    if 'cuecampaign' in x:
        return False
    if re.search(r'\b(kurir|driver|pengemudi|ojek)\b',x) and re.search(
            r'\b(salah alamat|salah lokasi|tidak ketemu|menunggu|sudah sampai|sudah tiba)\b',x):
        return True
    imminent=r'\b(angka|satu|dua|tiga|empat|lima|sepuluh|one|two|three|five|ten) (menit|mnt|minutes?|detik|seconds?)\b'
    event=r'\b(berangkat|mulai|dimulai|batal|gantiin|start|starts|leaves|tutup|kumpul|ditutup|deadline)\b'
    return bool((re.search(imminent,x) and re.search(event,x)) or
                (re.search(r'\b(ujian|sidang|kelas|rapat|wawancara)\b',x) and
                 re.search(r'\b(dimajukan|pindah|dipindahkan|dibatalkan)\b',x) and
                 re.search(r'\b(sekarang|langsung|segera|sudah|udah|menit)\b',x)))


def page_intent(x):
    patterns=[r'cueacademic|learn|beginners?|courses?|lesson|lectures?|textbooks?|syllabus|oer',
              r'cueoffice|workflows?|kanban|tasks?|workspaces?',
              r'cuemedia|streaming|episodes?|trailers?',
              r'cuefeed|retweet|pinboard|tweets?|newsfeed',
              r'cuestore|checkout|shopping|shop|cart|buy',
              r'cueutility|faq|support|bantuan']
    matches=[i for i,p in enumerate(patterns) if re.search(r'\b('+p+r')\b',x)]
    if 5 in matches and re.search(r'\b(faq|help center|support|pusat bantuan)\b',x):return 5
    return matches[0] if len(matches)==1 else None

ENGLISH=set('the is are am do did that I have has was my me you your our this it for help please course video submit would could can when where not to on with of about at will'.lower().split())

def english(text):
    return len(set(text.lower().split())&ENGLISH)>=2


def decisions(models,texts,domains,raw=None,urls=None):
    """Select message expert by language markers. Page model uses public training hosts only."""
    primary,aux=models
    raw=texts if raw is None else raw
    urls=domains if urls is None else urls
    task='pesan' if aux is not None else 'halaman'
    primary_x=[augment(x,task,t,u,primary.style) for x,t,u in zip(texts,raw,urls)]
    probs=primary.probabilities(primary_x,domains)
    if primary.path_strength:
        for i,x in enumerate(primary_x):
            hint=route_hint(x)
            if hint is not None:
                probs[i,hint]+=primary.path_strength
                probs[i]/=1+primary.path_strength
    limits=np.full(len(texts),primary.cutoff,dtype=float)
    if aux is not None:
        selected=[i for i,x in enumerate(texts) if not english(x)]
        if selected:
            probs[selected]=aux.probabilities([augment(texts[i],task,raw[i],'',aux.style) for i in selected],['']*len(selected))
            limits[selected]=aux.cutoff
    elif primary.intent:
        for i,x in enumerate(texts):
            hint=page_intent(x)
            if hint is not None:
                probs[i,hint]+=primary.intent
                probs[i]/=1+primary.intent
    pred=probs.argmax(axis=1)
    pred[(limits>0)&(probs[:,0]>=limits)]=0
    if aux is not None:
        for i,x in enumerate(texts):
            if incident(x):pred[i]=0
    return pred,probs[np.arange(len(texts)),pred]


def make_public(task,labels,specs=None):
    if specs is None:
        specs=json.loads(Path(__file__).with_name('public_weights.json').read_text(encoding='utf8'))
    return (PublicModel(specs[task],labels),PublicModel(specs['indonesia'],labels) if task=='pesan' else None)
