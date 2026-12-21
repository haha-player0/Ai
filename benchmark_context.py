"""Compare the frozen pre-revision detector and event policy on paired scenarios."""
from benchmark_frozen import decide as old_decide
from scrolling import train_scroll,check_session
from activity import replay
from evaluate import metrics
import json
from pathlib import Path

# id, app, observed feature, trace, expected action, legacy minutes/rate/unplanned, old feature
# A-C encode just the first four confirmed moves; no count inferred from elapsed time.
CASES=[
 ('A','Instagram','Reels','mmmm','Warn',35.1,11.4,1,'Feed / Reels / Explore'),
 ('B','YouTube','Shorts','mmmm','Warn',17.3,32.7,0,'Shorts'),
 ('C','Instagram','Reels','mmmm','Warn',2.3,63.1,1,'Feed / Reels / Explore'),
 ('D','Instagram','Reels','mmmm','Warn',5.8,63.4,1,'Feed / Reels / Explore'),
 ('01','TikTok','For You','mmm','Allow',50,0.06,1,'For You'),
 ('02','TikTok','For You','mmmm','Warn',1,4,0,'For You'),
 ('03','TikTok','For You','mmmmmm','Restrict',1,6,1,'For You'),
 ('04','Instagram','Reels','mmmgd','Allow',30,3,1,'Feed / Reels / Explore'),
 ('05','Instagram','Reels','mmmgdm','Warn',2,2,0,'Feed / Reels / Explore'),
 ('06','YouTube','Shorts','maamaam','Allow',60,1,1,'Shorts'),
 ('07','YouTube','Shorts','mmmmmm','Restrict',3,2,0,'Shorts'),
 ('08','Facebook','Reels','mmmm','Warn',4,1,1,'Feed / Reels'),
 ('09','Facebook','Reels','mmmmm','Warn',5,1,0,'Feed / Reels'),
 ('10','Facebook','Reels','mmmmmm','Restrict',20,0.3,1,'Feed / Reels'),
 ('11','YouTube','Kelas / tutorial','gggggg','Allow',120,0,0,'Kelas / tutorial'),
 ('12','Instagram','Melihat profil','gggggg','Allow',20,20,1,'Melihat profil'),
 ('13','TikTok','TikTok Shop','gggggg','Allow',30,35,1,'TikTok Shop'),
 ('14','Facebook','Marketplace','gggggg','Allow',45,45,1,'Marketplace'),
 ('15','Instagram','Explore','gggggg','Allow',40,45,1,'Feed / Reels / Explore'),
 ('16','Facebook','Feed biasa','mmmmmm','Allow',40,30,1,'Feed / Reels'),
 ('17','Instagram','Feed foto','mmmmmm','Allow',25,40,1,'Feed / Reels / Explore'),
 ('18','YouTube','Shorts','gggggg','Allow',40,40,1,'Shorts'),
 ('19','TikTok','For You','aaaaaa','Allow',65,0,1,'For You'),
 ('20','Instagram','Reels','mddmddmdd','Allow',40,38,1,'Feed / Reels / Explore'),
 ('21','YouTube','Shorts','mmmmdg','Warn',55,30,1,'Shorts'),
 ('22','TikTok','Membuat konten','ggggg','Allow',60,10,1,'Membuat konten'),
 ('23','Instagram','Reels','mmmmmm','Restrict',1,6,1,'Feed / Reels / Explore'),
 ('24','YouTube','Shorts','mmm','Allow',1,3,1,'Shorts')]
# Fault injection: the observed trace or feature is different from ground truth.
FAULTS=[
 ('F1','Instagram','Belum diketahui','mmmm','Warn','Reels tidak dikenali'),
 ('F2','TikTok','For You','mmm','Warn','Satu dari empat transisi hilang'),
 ('F3','Facebook','Reels','mmmm','Allow','Feed foto salah diidentifikasi sebagai Reels'),
 ('F4','YouTube','Shorts','mmmmm','Restrict','Satu dari enam transisi hilang'),
 ('F5','Instagram','Reels','mmmd','Allow','Notifikasi konten sama berulang'),
 ('F6','TikTok','For You','aaammmm','Warn','Autoplay sebelum empat transisi manual')]

def compare():
    old,_=train_scroll()
    rows=[]
    for key,p,f,events,expected,t,v,u,oldf in CASES:
        since={'A':27.1,'B':25.9,'C':17.5,'D':17.5}.get(key,t)
        data=dict(platform=p,activity=oldf,duration=t,speed=v,unplanned=bool(u),
                  profile='worker' if key=='D' else 'student',intent='unknown')
        result=check_session(old,t,v,bool(u),since,'video' if p in ('YouTube','TikTok') else 'social')
        previous=old_decide(data,result)['action']
        rows.append(dict(id=key,expected=expected,old=previous,new=replay(p,f,events)['action']))
    faults=[dict(id=k,expected=y,new=replay(p,f,e)['action'],reason=r) for k,p,f,e,y,r in FAULTS]
    def binary(items,col):
        return metrics([int(r['expected']!='Allow') for r in items],
                       [int(r[col] in ('risk','Warn','Restrict')) for r in items],[0,1])
    return dict(cases=rows,faults=faults,old=binary(rows,'old'),new=binary(rows,'new'),
                noisy=binary(faults,'new'),actions=metrics([r['expected'] for r in rows],
                [r['new'] for r in rows],['Allow','Warn','Restrict']))

if __name__=='__main__':
    r=compare()
    Path('results').mkdir(exist_ok=True)
    Path('results/context.json').write_text(json.dumps(r,indent=2))
    for k in ['old','new','actions','noisy']:
        print(k,r[k]['matrix'],r[k]['accuracy'])
    for row in r['cases']+r['faults']:
        if row['expected']!=row['new'] or ('old' in row and (row['old']=='risk')!=(row['expected']!='Allow')):print(row)
