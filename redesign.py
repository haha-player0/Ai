"""Train on development splits only. The external evaluation is a separate entry point."""
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score,log_loss,confusion_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB
from public_model import encoded,pack,unpack,transform,representation
from context_features import augment
import deepfocus as d
from train_public import prepare,key

ROOT=Path('private')
def norm(t):return key(d.clean(t,d.BASE))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def data(task):
    # Read raw snapshots rather than a serialized training cache.
    tr,va,prior=prepare(task)
    if task=='pesan':return tr,va,prior
    w=pd.read_json(ROOT/'routes.json')
    w['text']=w.title
    w['domain']=w.url.map(d.host)
    w['group']=w.dom
    w['source']='routes'
    w['k']=w.title.map(norm)
    w['x']=[representation(t,h,d.clean,d.BASE,d.enrich) for t,h in zip(w.title,w.domain)]
    w=w[~w.k.isin(set(pd.concat([tr,va,prior]).text.map(norm))) & w.k.ne('')]
    w=w[~w.groupby('k').y.transform('nunique').gt(1)].sort_values(['k','url']).drop_duplicates('k')
    # Move every previously encountered site out of the new holdout.
    known=set(pd.concat([tr,va,prior]).domain)
    def seen(h):return any(x==h or x.endswith('.'+h) or h.endswith('.'+x) for x in known if x)
    w.loc[w.dom.map(seen),'split']='train'
    tr=pd.concat([tr,w[w.split=='train']],ignore_index=True)
    return tr,w[w.split=='dev'].copy(),w[w.split=='test'].copy()

def features(rows,task,style):
    return [augment(r.x,task,r.text,getattr(r,'url',''),style) for r in rows.itertuples()]

def fit(train,val,task):
    message=task=='pesan'
    labs=d.LABELS[task]
    n=len(labs)
    trials=[]
    best=None
    for style,width in ([('speech',16384),('speech',4096)] if message else [('title',4096),('route',4096)]):
        raw=encoded(features(train,task,style),width)
        idf=pack(np.log((len(train)+1)/(raw.getnnz(axis=0)+1))+1)
        X=transform(raw,unpack(idf))
        V=transform(encoded(features(val,task,style),width),unpack(idf))
        for name,model in [('LR',LogisticRegression(C=4,max_iter=250)),('SVM',LinearSVC(C=.6,random_state=28)),('NB',MultinomialNB(alpha=.1))]:
            for balanced in (False,True):
                weights=(len(train)/(n*np.bincount(train.y)[train.y]))**.65 if balanced else np.ones(len(train))
                model.fit(X,train.y,sample_weight=weights)
                if name=='NB':coef,bias=model.feature_log_prob_,model.class_log_prior_
                else:coef,bias=model.coef_,model.intercept_
                coef=pack(coef-coef.mean(axis=0))
                logits=V@unpack(coef).T+bias
                def soft(t):
                    z=np.exp((logits-logits.max(axis=1,keepdims=True))/t)
                    return z/z.sum(axis=1,keepdims=True)
                temp=min([.25,.35,.5,.75,1,1.5,2,3,5],key=lambda t:log_loss(val.y,soft(t),labels=range(n)))
                probs=soft(temp)
                for cut in ([.12,.16,.20,.25,.30,.35,.4] if message else [0]):
                    pred=np.where(probs[:,0]>=cut,0,probs.argmax(1)) if message else probs.argmax(1)
                    cm=confusion_matrix(val.y,pred,labels=range(n))
                    acc=np.trace(cm)/len(val)
                    f1=np.mean(2*np.diag(cm)/np.maximum(1,cm.sum(0)+cm.sum(1)))
                    rec=cm[0,0]/max(1,cm[0].sum())
                    loss=(cm[:2,2:5].sum()/max(1,cm[:2].sum())) if not message else 0
                    score=f1+.35*min(rec,.9) if message else (acc+f1)/2-.25*loss
                    trial=dict(kind=name,style=style,width=width,temp=temp,balanced=balanced,cutoff=cut,accuracy=acc,macro_f1=f1,recall0=rec,objective=score)
                    trials.append(trial)
                    if best is None or score>best[0]['objective']:
                        best=(trial,dict(**trial,coef=coef,idf=idf,bias=bias.tolist(),hosts={},strength=0))
            print(task,style,width,name,best[0],flush=True)
    return best[1],dict(selected=best[0],trials=trials)

if __name__=='__main__':
    specs=json.loads(Path('public_weights.json').read_text())
    report={}
    for task in ['halaman','pesan']:
        tr,va,_=data(task)
        specs[task],report[task]=fit(tr,va,task)
        report[task].update(train=int(len(tr)),validation=int(len(va)),train_sources=tr.source.value_counts().to_dict())
        (ROOT/'candidate.json').write_text(json.dumps(specs,separators=(',',':')))
        Path('redesign_validation.json').write_text(json.dumps(report,indent=1))
