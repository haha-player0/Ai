"""Frozen test. Requires the cleaned data prepared by train_public. Do not select models here."""
import hashlib
from itertools import combinations
from pathlib import Path
import json
import numpy as np
import deepfocus as d
from evaluate import metrics,challenge,text_eval
from train_public import prepare,key
from public_model import decisions
from challenge import ROUTING


def report(task,parts):
    tr,va,te=parts
    for a,b in combinations(parts,2):
        def norm(part):return {key(d.clean(t,d.BASE)) for t in part.text}
        assert norm(a).isdisjoint(norm(b))
        def groups(part):return set(part[part.source.isin(['web','forum'])].group)
        assert groups(a).isdisjoint(groups(b))
        if task=='halaman':
            assert set(a[a.source=='web'].domain).isdisjoint(b.domain)
    model=d.deployed(task)
    y,s=decisions(model,list(te.x),list(te.domain))
    labels=d.LABELS[task]
    truth=[labels[i] for i in te.y]
    pred=[labels[i] for i in y]
    target=[d.policy(task,k,1.,'Belajar') for k in truth]
    actions=[d.policy(task,k,float(sc),'Belajar',text=t) for k,sc,t in zip(pred,s,te.text)]
    rules=[d.rule(task,(d.clean(t,d.BASE)+' '+h).strip()) for t,h in zip(te.text,te.domain)]
    base=labels[int(tr.y.mode()[0])]
    names=['Kirim','Tahan'] if task=='pesan' else ['Izinkan','Blokir','Peringatkan']
    errors=[[i,t,p,a,b] for i,(t,p,a,b) in enumerate(zip(truth,pred,target,actions)) if t!=p or a!=b]
    Path('private/'+task+'_errors.json').write_text(json.dumps(errors,ensure_ascii=False))
    error_groups={}
    for i,t,p,a,b in errors:
        code=f'{t} → {p} | {a} → {b}'
        error_groups.setdefault(code,[]).append(i)
    return dict(error_indices=error_groups,model=metrics(truth,pred,labels),action=metrics(target,actions,names),
                rules=metrics(truth,rules,labels),majority=metrics(truth,[base]*len(te),labels),
                urgent_held=sum(t==d.U and a=='Tahan' for t,a in zip(truth,actions)),
                productive_blocked=sum(t in [d.E,d.W] and a=='Blokir' for t,a in zip(truth,actions)),
                productive=sum(t in [d.E,d.W] for t in truth))


if __name__=='__main__':
    results={task:report(task,prepare(task)) for task in d.LABELS}
    results['development']=challenge()
    results['development']['routing']=text_eval('pesan',d.deployed('pesan'),
            [dict(text=t,final=k) for k,v in ROUTING.items() for t in v])
    for task,r in list(results.items())[:-1]+list(results['development'].items()):
        for field,v in r.items():
            if isinstance(v,dict):v.pop('_hits',None)
        print(task,{k:v['correct'] if isinstance(v,dict) else v for k,v in r.items() if k!='error_indices'},r['model']['n'],r['model']['macro'],r['model']['matrix'],r['action']['matrix'])
    results['weights_sha256']=hashlib.sha256(Path('public_weights.json').read_bytes()).hexdigest()
    Path('public_test.json').write_text(json.dumps(results,indent=1,ensure_ascii=False))
