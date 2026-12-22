"""Deployment checks. Reusing benchmark cohorts makes these follow-ups diagnostic."""
import subprocess,json,joblib
from pathlib import Path
import numpy as np
from neural import reference,partition,ROOT,action,baseline,infer,d
from nn_benchmark import fresh_pages,forums,compare

def browser(frame):
    raw=json.dumps([[r.text[:320],r.domain,r.url] for r in frame.itertuples()])
    z=np.array(json.loads(subprocess.check_output(['node','nn_browser.mjs'],input=raw,text=True)))
    a,p,b,q=z.T[:4]
    mixed=frame.domain.str.contains(r'(?:^|\.)(?:youtube|tiktok|instagram|facebook)\.com$').to_numpy()
    truth=frame.y.to_numpy()
    expected=np.isin(truth,[2,3,4])
    def alerts(k,s):return (s>=.75)&np.isin(k,[2,3,4])&~mixed
    old=alerts(a,p);new=alerts(b,q)
    result={}
    for name,y,show in [('baseline',a,old),('net',b,new),('agreement',b,new&old)]:
        result[name]=dict(model=compare(truth.tolist(),y.astype(int).tolist(),list(range(6))),
            reminder=compare(expected.astype(int).tolist(),show.astype(int).tolist(),[0,1]),
            productive_alerts=int(sum(show&(truth<2))))
        print(name,result[name]['model']['accuracy'],result[name]['reminder']['accuracy'],result[name]['productive_alerts'],flush=True)
    return result

def message(frame):
    artifact=joblib.load(ROOT/'nn_pesan.joblib')
    y,s=infer('pesan',frame,artifact)[artifact[2]['selected']]
    a,p=baseline('pesan',frame)
    # Never demote a previously urgent message. Low-confidence safeguards still apply.
    keep=a==0
    y[keep]=0;s[keep]=p[keep]
    truth=frame.y.to_numpy()
    out=action('pesan',frame,y,s)
    goals=reference('pesan',truth)
    r=dict(model=compare(truth.tolist(),y.tolist(),[0,1,2]),action=compare(goals,out,['Kirim','Tahan']))
    print(r['model']['accuracy'],r['action']['accuracy'],r['action']['matrix'],flush=True)
    return r

if __name__=='__main__':
    tr,v,t=parts=partition('halaman')
    result={'browser':{k:browser(f) for k,f in [('primary',t),('fresh',fresh_pages(parts))]}}
    tr,v,t=parts=partition('pesan')
    result['union']={k:message(f) for k,f in [('validation',v),('primary',t),('transfer',forums(parts)[0])]}
    Path('nn_followup.json').write_text(json.dumps(result,separators=(',',':')))
