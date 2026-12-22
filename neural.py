"""Neural model candidates, frozen partitions, validation-only selection."""
from pathlib import Path
import json,re,hashlib
import numpy as np
import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.metrics import confusion_matrix,log_loss
from scipy.special import softmax
from public_model import decisions,representation,incident,english
from context_features import augment
import deepfocus as d

ROOT=Path('private')
ARCH=[('ANN',(64,),0.,'relu'),('Deep',(96,48,24),.4,'relu'),('Tanh',(80,32),0.,'tanh')]
def partition(task):
    if task=='spam':
        from research_eval import inputs
        a,b,c,_=inputs()
        return [f.assign(y=(f.source_label=='spam').astype(int),x=f.text,domain='',url='') for f in (a,b,c)]
    from redesign import data
    return data(task)

def encode(task,df):
    if task=='spam':return df.text.tolist()
    return [augment(r.x,task,r.text,getattr(r,'url',''),'speech' if task=='pesan' else 'route') for r in df.itertuples()]

def baseline(task,df):
    bundle=d.deployed(task)
    return decisions(bundle,list(df.x),list(df.domain),list(df.text),list(df.get('url',df.domain)))

def outputs(task,df,probs,cut,base=None):
    y=probs.argmax(1)
    if task=='pesan':
        y[probs[:,0]>=cut]=0
        for i,x in enumerate(df.x):
            if incident(x):y[i]=0
    if task=='spam':y=(probs[:,1]>=cut).astype(int)
    s=probs[np.arange(len(y)),y].copy()
    if task=='pesan':
        local=np.array([not english(x) for x in df.x])
        y[local]=base[0][local];s[local]=base[1][local]
    return y,s

def action(task,df,y,s):
    labels=d.LABELS[task]
    return [d.policy(task,labels[i],p,'Belajar',text=t) for i,p,t in zip(y,s,df.text)]

def reference(task,truth):
    return [d.policy(task,d.LABELS[task][i],1.,'Belajar') for i in truth]

def evaluate_validation(task,df,y,s):
    truth=df.y.to_numpy()
    cm=confusion_matrix(truth,y,labels=np.arange(2 if task=='spam' else len(d.LABELS[task])))
    f1=(2*np.diag(cm)/np.maximum(1,cm.sum(1)+cm.sum(0))).mean()
    acc=(truth==y).mean()
    if task=='spam':return dict(acc=acc,f1=f1,objective=f1)
    actions=action(task,df,y,s)
    goal=reference(task,truth)
    act=np.mean(np.array(actions)==goal)
    high=np.isin(truth,[0] if task=='pesan' else [0,1])
    harm=np.mean(np.array(actions)[high]==('Tahan' if task=='pesan' else 'Blokir'))
    return dict(acc=acc,f1=f1,action=act,harm=harm,objective=.35*acc+.3*f1+.35*act-.35*harm)

def train(task):
    import joblib
    tr,v,_=partition(task)
    base=None if task=='spam' else baseline(task,v)
    # Train vocabularies on train only. Numeric artifacts remain local.
    vec=FeatureUnion([('w',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,max_features=5500,min_df=2,dtype=np.float32)),
                      ('c',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),sublinear_tf=True,max_features=4500,min_df=2,dtype=np.float32))])
    X=vec.fit_transform(encode(task,tr));V=vec.transform(encode(task,v))
    trials={};models=[];scores=[]
    def tune(name,logits):
        best=None
        for temp in [.6,1.,1.4,2.,3.]:
            p=softmax(logits/temp,axis=1)
            for cut in ({'pesan':[.12,.2,.25,.35,.45],'halaman':[0],'spam':[.25,.4,.5,.65]})[task]:
                y,s=outputs(task,v,p,cut,base)
                stats=evaluate_validation(task,v,y,s)
                rec=dict(temp=temp,cut=cut,**stats)
                if best is None or rec['objective']>best['objective']:best=rec
        print(task,name,best,flush=True)
        return best
    for j,(name,hidden,balance,activation) in enumerate(ARCH):
        net=MLPClassifier(hidden_layer_sizes=hidden,activation=activation,batch_size=512 if task=='pesan' else 128,
            random_state=224+j,learning_rate_init=.003,alpha=.01,shuffle=True)
        weights=(len(tr)/(np.bincount(tr.y)[tr.y]*len(set(tr.y))))**balance
        best_loss=float('inf');best=None
        curve=[]
        for epoch in range(14 if task=='pesan' else 24):
            net.partial_fit(X,tr.y,classes=np.arange(tr.y.nunique()),sample_weight=weights.astype('float32'))
            loss=log_loss(v.y,net.predict_proba(V).astype('float64')/net.predict_proba(V).astype('float64').sum(axis=1,keepdims=True))
            curve.append(loss)
            if loss<best_loss:
                best_loss=loss;best=([a.copy() for a in net.coefs_],[a.copy() for a in net.intercepts_],epoch+1)
            if epoch+1-best[2]>=4:break
        net.coefs_,net.intercepts_,ep=best
        net._optimizer=None
        models.append(net)
        z=np.log(np.maximum(net.predict_proba(V),1e-12));scores.append(z)
        trials[name]=dict(**tune(name,z),epochs=ep,validation_logloss=curve)
    trials['ensemble']=tune('ensemble',np.mean(scores,axis=0))
    selected=max(trials,key=lambda k:trials[k]['objective'])
    report=dict(selected=selected,trials=trials,train=len(tr),validation=len(v))
    if base is not None:report['baseline']=evaluate_validation(task,v,*base)
    joblib.dump((vec,models,report),ROOT/('nn_'+task+'.joblib'),compress=2)
    (ROOT/('fit_'+task+'.json')).write_text(json.dumps(report,indent=1))
    print('selected',task,selected,flush=True)

def infer(task,frame,artifact):
    vec,models,report=artifact
    X=vec.transform(encode(task,frame))
    logits=[np.log(np.maximum(m.predict_proba(X),1e-12)) for m in models]
    logits.append(np.mean(logits,axis=0))
    base=None if task=='spam' else baseline(task,frame)
    return {k:outputs(task,frame,softmax(z/cfg['temp'],axis=1),cfg['cut'],base)
            for (k,cfg),z in zip(report['trials'].items(),logits)}

if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:train(name)

def protected(task,base,new):
    # Preserve all previous urgent deliveries and prevent new blocking decisions.
    a,p=base
    b,q=new
    if task=='pesan':
        keep=((a==0)|(p<.55)) & (b!=0) & (q>=.55)
    elif task=='halaman':
        keep=~(np.isin(a,[2,3,4])&(p>=.55)) & (np.isin(b,[2,3,4])&(q>=.55))
    else:raise ValueError(task)
    return np.where(keep,a,b),np.where(keep,p,q)
