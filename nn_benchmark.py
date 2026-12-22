"""Locked settings. Report all experiments, no test-based threshold tuning."""
import json,joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import FeatureUnion
from transfer import forums
from redesign import norm
from neural import reference,ROOT,d,partition,infer,baseline,action,protected,representation
from nn_extra import compare
from field import clustered_interval
from pathlib import Path
from itertools import combinations
import hashlib

def fresh_pages(parts):
    w=pd.read_json(ROOT/'nn_sites.json')
    old=pd.concat(parts)
    known=set(old.domain)|set(pd.read_json(ROOT/'web.json').host.map(d.host))|set(pd.read_json(ROOT/'routes.json').dom)
    seen=set(old.text.map(norm))|set(pd.read_json(ROOT/'web.json').title.map(norm))|set(pd.read_json(ROOT/'routes.json').title.map(norm))
    w['domain']=w.url.map(d.host)
    w['k']=w.text.map(norm)
    w=w[~w.group.map(lambda g:any(h and (g==h or g.endswith('.'+h) or h.endswith('.'+g)) for h in known))]
    w=w[~w.k.isin(seen)&w.k.ne('')]
    w=w[w.groupby('k').y.transform('nunique')==1].sort_values(['k','url']).drop_duplicates('k')
    w['x']=[representation(t,h,d.clean,d.BASE,d.enrich) for t,h in zip(w.text,w.domain)]
    assert w.y.nunique()==6
    return w

def old_spam(tr,test):
    v=FeatureUnion([('w',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,min_df=2)),
                    ('c',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),sublinear_tf=True,min_df=2))])
    model=LinearSVC(C=1,class_weight='balanced',random_state=2026).fit(v.fit_transform(tr.text),tr.y)
    return (model.decision_function(v.transform(test.text))>=-.25).astype(int),None

def paired(task,f,artifact,tr):
    models=infer(task,f,artifact)
    base=old_spam(tr,f) if task=='spam' else baseline(task,f)
    if task!='spam':models['guarded']=protected(task,base,models[artifact[2]['selected']])
    models={'baseline':base,**models}
    lab=['ham','spam'] if task=='spam' else d.LABELS[task]
    truth=f.y.to_numpy()
    report={}
    for name,(y,s) in models.items():
        r={'model':compare([lab[i] for i in truth],[lab[i] for i in y],lab)}
        if task!='spam':
            a=action(task,f,y,s)
            target=reference(task,truth)
            r['action']=compare(target,a,['Kirim','Tahan'] if task=='pesan' else ['Izinkan','Blokir','Peringatkan'])
            r['urgent_held']=sum(1 for k,b in zip(truth,a) if task=='pesan' and k==0 and b=='Tahan')
            r['productive_blocked']=sum(1 for k,b in zip(truth,a) if task=='halaman' and k<2 and b=='Blokir')
        report[name]=r
        for metric in ['model','action']:
            if metric not in r:continue
            e=set(r[metric]['error_positions'])
            old=set(report['baseline'][metric]['error_positions'])
            delta=np.array([int(i in old)-int(i in e) for i in range(len(f))])
            r[metric]['paired_delta']=float(delta.mean())
            if name!='baseline':
                r[metric]['delta_ci95']=clustered_interval([{'participant':g} for g in f.group],delta)
        print(name,round(r['model']['accuracy']*100,2),round(r.get('action',{}).get('accuracy',0)*100,2),r.get('urgent_held'),r.get('productive_blocked'),flush=True)
    return dict(n=len(f),groups=int(f.group.nunique()),support=np.bincount(truth).tolist(),experiments=report)

def run(task):
    parts=partition(task)
    train,val,test=parts
    for a,b in combinations(parts,2):
        assert set(a.text.map(norm)).isdisjoint(b.text.map(norm))
    artifact=joblib.load(ROOT/('nn_'+task+'.joblib'))
    data=dict(fit=artifact[2])
    frames={'primary':test}
    if task=='pesan':frames['transfer']=forums(parts)[0]
    if task=='halaman':frames['fresh']=fresh_pages(parts)
    for name,f in frames.items():
        print(task,name,len(f),flush=True)
        data[name]=paired(task,f,artifact,train)
    Path('nn_'+task+'.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))

if __name__=='__main__':
    import sys
    for task in sys.argv[1:]:run(task)
