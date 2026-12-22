"""Local blind annotation of public SMS. Source labels and predictions stay out of the prompt."""
import csv,json,sys,random
from sklearn.metrics import cohen_kappa_score
import deepfocus as d
from evaluate import metrics
from research_eval import inputs,ROOT

UNKNOWN='Konteks kurang'
LABELS=[*d.LABELS['pesan'],UNKNOWN]

def ratings(path,valid):
    if not path.exists():return {}
    with path.open(encoding='utf8') as f:rows=list(csv.DictReader(f))
    data={r['sample_id']:r['rating'] for r in rows}
    if len(rows)!=len(data) or not set(data)<=valid or not set(data.values())<=set(LABELS):
        raise ValueError('Periksa ID dan label')
    return data

def run(which):
    test=inputs()[2]
    ids=set(test.sample_id)
    paths={a:ROOT/('ratings_'+a+'.csv') for a in ('A','B','review')}
    target=ids
    if which in ('review','score'):
        a,b=[ratings(paths[x],ids) for x in ('A','B')]
        if set(a)!=ids or set(b)!=ids:raise ValueError('Selesaikan kedua anotasi independen')
        kappa=float(cohen_kappa_score([a[i] for i in sorted(ids)],[b[i] for i in sorted(ids)]))
        print('Cohen kappa',kappa)
        if not kappa>=.70:raise ValueError('Kesepakatan rendah. Periksa pedoman.')
        target={i for i in ids if a[i]!=b[i]}
    if which!='score':
        path=paths[which]
        done=ratings(path,target)
        rows=[r for r in test.itertuples() if r.sample_id in target-set(done)]
        random.Random({'A':1,'B':2,'review':3}[which]).shuffle(rows)
        fresh=not path.exists()
        with path.open('a',newline='',encoding='utf8') as f:
            writer=csv.writer(f)
            if fresh:writer.writerow(['sample_id','rating'])
            for r in rows:
                print(r.text)
                ans=input('1 Urgen | 2 Penting–tunda | 3 Tidak penting | 4 Konteks kurang | q keluar > ').strip()
                if ans=='q':break
                if ans in ('1','2','3','4'):
                    writer.writerow([r.sample_id,LABELS[int(ans)-1]])
                    f.flush()
                else:print('Belum disimpan. Muncul lagi pada sesi berikutnya.')
        return
    final=ratings(paths['review'],target)
    if set(final)!=target:raise ValueError('Rekonsiliasi belum lengkap')
    labels=[final.get(i,a[i]) for i in test.sample_id]
    if not set(LABELS[:3])<=set(labels):raise ValueError('Kelas belum lengkap')
    report={'kappa':kappa,'n':len(labels),'insufficient_context':labels.count(UNKNOWN)}
    for name,specs in [('baseline',None),('candidate',d.candidate_specs())]:
        model=d.deployed('pesan',specs)
        y=[d.predict(model,t)[0] for t in test.text]
        m=metrics(labels,y,LABELS)
        m['disagreement_ids']=[i for i,h in zip(test.sample_id,m.pop('_hits')) if not h]
        report[name]=m
    with (ROOT/'urgency_exploratory.json').open('x') as f:json.dump(report,f,indent=1)

if __name__=='__main__':
    if sys.argv[1:] not in [['A'],['B'],['review'],['score']]:raise SystemExit('python rate_urgency.py A | B | review | score')
    run(sys.argv[1])
