"""Repeat the old Indonesia template folds. Synthetic sensor stress tests use unseen seeds."""
import json,random,warnings
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.svm import LinearSVC
from sklearn.neural_network import MLPClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score
from research_eval import inputs
from respondent_data import groups,sanitize,key
from neural import ARCH
from evaluate import metrics
from sensor_test import simulate
import deepfocus as d

def compare(y,p,classes):
    r=metrics(list(y),list(p),classes)
    r.pop('iid_interval95')
    r['error_positions']=[i for i,v in enumerate(r.pop('_hits')) if not v]
    return r

def indonesia():
    train,v,_,_=inputs()
    ext=pd.read_csv('private/sms.csv',keep_default_na=False)
    ext['source_label']=np.where(ext.seed_label==d.N,'spam','ham')
    ext['text']=ext.text.map(sanitize)
    ext['k']=ext.text.map(key)
    conflict=ext.groupby('k').source_label.transform('nunique')>1
    ext=ext[~conflict & ~ext.k.isin(set(pd.concat([train,v]).text.map(key))) & ext.k.ne('')].drop_duplicates('k').reset_index(drop=True)
    ext['group']=groups(list(ext.k))
    y=ext.source_label.to_numpy()
    folds=StratifiedGroupKFold(5,shuffle=True,random_state=2026).split(ext,y,ext.group)
    pred={k:np.empty(len(ext),dtype=object) for k in ['baseline','ANN','Deep','Tanh','ensemble']}
    for i,(a,b) in enumerate(folds):
        assert set(ext.iloc[a].group).isdisjoint(ext.iloc[b].group)
        tr=pd.concat([train,ext.iloc[a]])
        vec=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,min_df=2)),
                          ('char',TfidfVectorizer(ngram_range=(3,5),sublinear_tf=True,min_df=2,analyzer='char_wb'))])
        X=vec.fit_transform(tr.text);T=vec.transform(ext.iloc[b].text)
        t=(tr.source_label=='spam').astype(int)
        model=LinearSVC(C=1,class_weight='balanced',random_state=2026).fit(X,t)
        pred['baseline'][b]=np.where(model.decision_function(T)>=-.25,'spam','ham')
        scores=[]
        for j,(k,h,w,act) in enumerate(ARCH):
            net=MLPClassifier(hidden_layer_sizes=h,activation=act,random_state=224+j,learning_rate_init=.003,batch_size=256,alpha=.01,max_iter=10)
            net.fit(X.astype('f'),t,sample_weight=((len(t)/(2*np.bincount(t)[t]))**w).astype('f'))
            prob=net.predict_proba(T.astype('f'))[:,1]
            scores.append(prob)
            pred[k][b]=np.where(prob>=.5,'spam','ham')
        pred['ensemble'][b]=np.where(np.mean(scores,axis=0)>=.5,'spam','ham')
        print('ID fold',i+1,flush=True)
    return {k:compare(y,p,['ham','spam']) for k,p in pred.items()}

def signals(seed,negative):
    rng=random.Random(seed)
    n=rng.randrange(10)
    bad=rng.random()<=.10
    seen='photo' if negative else 'short'
    if bad:seen='short' if negative else 'unknown'
    retry=random.Random(75000+seed)
    received=0;last=0
    for i in range(1,n+1):
        lost=rng.random()<.18
        if not lost:rng.random()
        if lost and retry.random()<.18:continue
        received+=1;last=i
    # The classifier only sees what was delivered and the reported surface.
    x=[int(seen==k) for k in ['short','photo','unknown']]+[last/9,received/9]
    target,base=simulate(seed,True,True,negative)
    return x,target,base

def sensors():
    def batch(start,n):
        x,y,b=zip(*(signals(i,neg) for neg in [False,True] for i in range(start,start+n)))
        return np.array(x),np.array(y),np.array(b)
    X,t,_=batch(100000,4000)
    V,v,_=batch(200000,1000)
    models=[];val={}
    for j,(name,h,w,act) in enumerate(ARCH):
        net=MLPClassifier(hidden_layer_sizes=h,activation=act,max_iter=50,random_state=j+18,learning_rate_init=.005)
        net.fit(X,t)
        models.append(net)
        val[name]=float(f1_score(v,net.predict(V),average='macro'))
    val['ensemble']=float(f1_score(v,models[0].classes_[np.mean([m.predict_proba(V) for m in models],axis=0).argmax(1)],average='macro'))
    report=dict(validation=val,selected=max(val,key=val.get))
    for start in (0,300000):
        Z,y,base=batch(start,2000)
        pred={'baseline':base,**{k[0]:m.predict(Z) for k,m in zip(ARCH,models)}}
        pred['ensemble']=models[0].classes_[np.mean([m.predict_proba(Z) for m in models],axis=0).argmax(1)]
        def one(a,b):
            return dict(action=compare(a,b,['Allow','Warn','Restrict']),model=compare((a!='Allow').astype(int).tolist(),(b!='Allow').astype(int).tolist(),[0,1]))
        report[str(start)]={k:{'short':one(y[:2000],p[:2000]),'mixed':one(y,p)} for k,p in pred.items()}
    # Counterfactual stress: missing surface metadata is equally possible for both classes.
    X,y,base=batch(400000,2000)
    unavailable=(X[:,2]==1)|((np.arange(len(X))>=2000)&(X[:,0]==1))
    X[unavailable,:3]=[0,0,1]
    base[unavailable]='Allow'
    raw=models[0].predict(X)
    guarded=np.where(X[:,0]==1,raw,'Allow')
    report['symmetric_missing']={}
    for k,p in [('baseline',base),('ANN',raw),('guarded',guarded)]:
        report['symmetric_missing'][k]=one(y,p)
    return report

if __name__=='__main__':
    warnings.filterwarnings('ignore',category=ConvergenceWarning)
    for name,fn in [('sensors',sensors),('indonesia',indonesia)]:
        r=fn()
        Path('nn_'+name+'.json').write_text(json.dumps(r,separators=(',',':')))
        print(name,'done',flush=True)
