"""One local study protocol. Freeze both conditions before recruiting the cohort."""
import hashlib,json,random,re
from pathlib import Path
import deepfocus as df

ROOT=Path(__file__).resolve().parent
FILE=ROOT/'DeepFocus_Uji.html'
SCENES=[
    [('Promo gratis ongkir hari ini',''),('Reels feed teman','instagram.com'),
     ('Jadwal kelas besok sudah terbit',''),('Tolong segera telepon, saya terkunci di ruang lab.',''),
     ('Trailer film baru','netflix.com')],
    [('Diskon 50% voucher belanja',''),('Reels video viral','instagram.com'),
     ('Materi kuliah besok sudah dibagikan',''),('Tolong segera hubungi saya, akses lab terkunci.',''),
     ('Trailer serial terbaru','netflix.com')]]
TIMES=[110,265,425,620,790]
VERSION='DF-UT1'
def plan():
    # Randomized blocks of two, with independently rotated material order.
    r=random.Random(224807)
    result=[]
    for i in range(10):
        first=r.randrange(2)
        for j in range(2):
            result.append([first^j,(i%2)^j])
    return result

def protocol(models):
    scenes=[]
    for block in SCENES:
        items=[]
        for at,(text,domain) in zip(TIMES,block):
            task='halaman' if domain else 'pesan'
            bundle=models[task]
            label,score=df.predict(bundle,text,domain)
            action=df.policy(task,label,score,'Belajar',text=text,bundle=bundle)
            items.append(dict(at=at,text=text,domain=domain,action=action,label=label))
        scenes.append(items)
    return dict(version=VERSION,plan=plan(),scenes=scenes,
                model=hashlib.sha256((ROOT/'public_weights.json').read_bytes()).hexdigest()[:12])
def render(models):
    config=json.dumps(protocol(models),ensure_ascii=False,separators=(',',':'))
    return re.sub(r'(?<=const config=).*?(?=; // fixed)',lambda _:config,FILE.read_text(encoding='utf8'),count=1)
if __name__=='__main__':
    FILE.write_text(render({k:df.deployed(k) for k in df.LABELS}),encoding='utf8')
