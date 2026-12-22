"""Exercise the shipped page models on paired examples and the reference-only control."""
import json,subprocess
from pathlib import Path
import pandas as pd
import deepfocus as d
from page_inference import page,advise
from nn_extra import compare
from nn_benchmark import fresh_pages,partition
from challenge import PAGES

def test(frame):
    base=d.deployed('halaman')
    rows=list(frame.itertuples())
    cases=json.dumps([[r.text[:320],r.domain,r.url] for r in rows])
    js=json.loads(subprocess.check_output(['node','nn_browser.mjs'],input=cases,text=True))
    truth=[d.LABELS['halaman'][r.y] for r in rows]
    target=[d.policy('halaman',k,1.,'Belajar') for k in truth]
    old=[d.predict(base,r.text,r.url) for r in rows]
    new=[advise(base,r.text,r.url,'Belajar')[:2] for r in rows]
    diff=0
    for r,pred in zip(rows,js):
        label,score=page(r.text[:320],r.url)
        diff+=int(label!=d.LABELS['halaman'][pred[2]] or abs(score-pred[3])>1e-5)
    result={'js_python_mismatch':diff}
    for j,k in [('before',0),('after',4)]:
        rem=[p[k] in (2,3,4) and p[k+1]>=.75 for p in js]
        result['browser_'+j]=dict(label_correct=sum(int(p[k])==r.y for p,r in zip(js,rows)),
            reminder_correct=sum(b==(r.y in (2,3,4)) for b,r in zip(rem,rows)),
            productive_alerts=sum(b and r.y<2 for b,r in zip(rem,rows)))
    for name,pairs in [('before',old),('after',new)]:
        actions=[d.policy('halaman',k,s,'Belajar') for k,s in pairs]
        result[name]={'model':compare(truth,[k for k,s in pairs],d.LABELS['halaman']),
                      'action':compare(target,actions,['Izinkan','Blokir','Peringatkan']),
                      'productive_blocked':sum(k in [d.E,d.W] and p=='Blokir' for k,p in zip(truth,actions))}
    print(len(rows),diff,[(name,result[name]['model']['accuracy'],result[name]['action']['accuracy'],result[name]['productive_blocked']) for name in ('before','after')],flush=True)
    return result

if __name__=='__main__':
    parts=partition('halaman')
    w=pd.read_csv('private/visits_1200.csv',keep_default_na=False)
    wiki=w.assign(text=w.title,domain=w.domain_proxy,url='https://en.wikipedia.org/',y=0)
    old=pd.DataFrame([dict(text=t,domain=d.host(h),url='https://'+h,y=y) for y,t,h in PAGES])
    r={k:test(v) for k,v in [('primary',parts[2]),('fresh',fresh_pages(parts)),('challenge',old),('wiki',wiki)]}
    Path('nn_runtime.json').write_text(json.dumps(r,separators=(',',':')))
