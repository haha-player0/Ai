"""Build deployable classifiers without embedding source messages. See PUBLIC_DATA.md."""
from pathlib import Path
import hashlib,json,re
import pandas as pd
import numpy as np
import deepfocus as d
from public_model import PublicModel,pack,encoded,transform,representation,unpack
from sklearn.metrics import f1_score,accuracy_score,recall_score,log_loss
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import RandomForestClassifier
from evaluate import metrics
from challenge import PAGES,CASES,ROUTING
from edge import extra

ROOT=Path('private')
SEED=1761
sources={}
def key(s):return re.sub(r'\W+',' ',s.lower()).strip()
def split(g):
    # Repeated templates stay together. Use identical partitions for all candidates.
    rng=GroupShuffleSplit(1,test_size=.15,random_state=SEED)
    rest,test=next(rng.split(g,groups=g))
    sub,valid=next(GroupShuffleSplit(1,test_size=.15/.85,random_state=SEED+1).split(rest,groups=g[rest]))
    return rest[sub],rest[valid],test

def row(t,h,y,src,g):
    return dict(text=t,domain=d.host(h),y=int(y),source=src,group=str(g))
def public_pages():
    w=pd.read_json(ROOT/'web.json')
    # Reconcile off-topic results from social/video searches before training.
    corrections={5:[61,*range(65,71),178,179,*range(215,223),318,319,334,336,*range(353,361),381,384,433,471,500,505,507,508,554,556,575,587],
       0:[294,295,296,298,300,301,382,383],1:[254,257,297,299,386,387,388,390,391,392,393,506,509,510,549,590,591,592,593,594,596,597]}
    if hashlib.sha256((ROOT/'web.json').read_bytes()).hexdigest()=='1599fc74039ac366c37fc4713b608bdbf49bb13f0eb7020e77633537bfedb355':
        for label,idx in corrections.items():w.loc[idx,'label']=label
    w['norm']=w.title.map(lambda t:key(d.clean(t,d.BASE)))
    w['h']=w.host.map(d.host)
    # Hold back old challenge titles entirely. No weighting by model errors.
    held={key(d.clean(t,d.BASE)) for _,t,h in PAGES}
    conflict=w.groupby(['norm','h']).label.transform('nunique')>1
    w=w[~conflict&~w.norm.isin(held)&w.norm.ne('')].drop_duplicates(['norm','h'])
    sources['web_conflicts']=int(conflict.sum())
    return [row(r.title,r.host,r.label,'web',r.site) for r in w.itertuples()]

def public_messages():
    f=pd.read_csv(ROOT/'Stanford.csv')
    f['y']=np.select([f.Urgency_1_7>=5,f.Urgency_1_7>=3],[0,1],default=2)
    f['norm']=f.post_text.map(lambda t:key(d.clean(t,d.BASE)))
    conflict=f.groupby('norm').y.transform('nunique')>1
    sources['forum_conflicting_rows']=int(conflict.sum())
    f=f[~conflict&f.norm.ne('')].drop_duplicates('norm')
    result=[row(r.post_text,'',r.y,'forum',' '.join(r.norm.split()[:12])) for r in f.itertuples()]
    sms=pd.read_csv(ROOT/'sms.csv').fillna('')
    # Project weak labels for promotions and scams. These are training-only.
    for i,r in sms.iterrows():
        if r.seed_label==d.N:result.append(row(r.text,'',2,'sms',r.group))
    # Exploratory annotations on already redacted Indonesian SMS. Not respondent truth.
    local={0:[605,789,1024,1061,1080,1093,1119],
           1:[575,589,599,633,634,639,646,656,662,663,672,683,688,714,750,759,763,772,781,785,794,808,811,819,823,847,854,869,887,894,921,975,982,991,992,1009,1010,1027,1028,1029,1043,1051,1068,1096,1097,1112],
           2:[578,579,607,608,616,642,645,667,699,700,705,736,749,752,778,814,835,862,935,984,1021,1041,1058,1066,1071,1087,1115]}
    if hashlib.sha256((ROOT/'sms.csv').read_bytes()).hexdigest()=='d62a239007a4472519bfc282772c8b5e48deae53fbd87f01ed5a0640a0db0fea':
        for y,idx in local.items():
            for i in idx:
                assert sms.loc[i,'final']==''
                result.append(row(sms.loc[i,'text'],'',y,'pilot_sms',str(i)))
    return result

def anchors(task):
    base=d.demo(task)
    return [row(r.text,r.domain,d.LABELS[task].index(r.final),'anchor',r.group) for r in base.itertuples()]+[row(t,h,y,'anchor','extra') for y,t,h in extra(task)]

def prepare(task):
    f=pd.DataFrame(public_messages() if task=='pesan' else public_pages())
    g=f[f.source.isin(['forum','web'])].reset_index(drop=True)
    train,val,test=split(g.group.to_numpy())
    if task=="halaman":
        from sklearn.model_selection import StratifiedGroupKFold
        splits=list(StratifiedGroupKFold(7,shuffle=True,random_state=SEED).split(g,g.y,g.group))
        # Balance class support without consulting predictions.
        def cost(a):return sum(abs(np.bincount(g.y.iloc[a],minlength=6)-np.bincount(g.y)/7))
        ix=sorted([b for a,b in splits],key=cost)
        val,test=ix[:2]; train=np.concatenate(ix[2:])
    extra_rows=pd.concat([f[~f.source.isin(['forum','web'])],pd.DataFrame(anchors(task))],ignore_index=True)
    norm=lambda t:key(d.clean(t,d.BASE))
    held=set(g.iloc[np.r_[val,test]].text.map(norm))
    extra_rows=extra_rows[~extra_rows.text.map(norm).isin(held)]
    tr=pd.concat([g.iloc[train],extra_rows],ignore_index=True)
    sets=[tr,g.iloc[val].copy(),g.iloc[test].copy()]
    if task=='halaman':
        # Do not allow a shared title to span sites across splits.
        for i in (0,1):
            others=set(pd.concat(sets[i+1:]).text.map(norm))
            sets[i]=sets[i][~sets[i].text.map(norm).isin(others)].copy()
    for part in sets:
        part['x']=[representation(t,h,d.clean,d.BASE,d.enrich) for t,h in zip(part.text,part.domain)]
    return sets

def summarize(y,z):
    return [round(float(accuracy_score(y,z)),5),round(float(f1_score(y,z,average='macro')),5),round(float(recall_score(y,z,labels=[0],average='macro',zero_division=0)),5)]

def fit_public(task,parts):
    tr,va,te=parts
    labels=d.LABELS[task]; n=len(labels)
    width=4096 if n==3 else 2048
    raw=encoded(tr.x,width)
    idf=pack(np.log((len(tr)+1)/(raw.getnnz(axis=0)+1))+1)
    X=transform(raw,unpack(idf))
    V=transform(encoded(va.x,width),unpack(idf))
    freq={}
    for h,g in tr[tr.source=='web'].groupby('domain'):
        if len(g)>=3:freq[h]=np.bincount(g.y,minlength=n).tolist()
    results=[]
    models=[]
    from sklearn.metrics import precision_recall_fscore_support
    for tag,model in [('NB',MultinomialNB(alpha=.15)),('LR1',LogisticRegression(C=1,max_iter=180)),
                      ('LR5',LogisticRegression(C=5,max_iter=180)),('SVM',LinearSVC(C=.8,random_state=SEED))]:
        for boost in ([1,8] if n==3 else [1,3]):
            weights=np.where(tr.source.isin(['anchor','pilot_sms']),boost,1.)
            if n==3:weights*=np.where(tr.y==0,1.7,1.)
            model.fit(X,tr.y,sample_weight=weights)
            if tag=='NB':
                coef,bias=model.feature_log_prob_,model.class_log_prior_
            else:coef,bias=model.coef_,model.intercept_
            coef=pack(coef-coef.mean(axis=0))
            logits=V@unpack(coef).T+bias
            def prob(t):
                z=logits/t;z=np.exp(z-z.max(axis=1,keepdims=True))
                return z/z.sum(axis=1,keepdims=True)
            temp=min([.35,.5,.75,1,1.5,2,3,5],key=lambda t:log_loss(va.y,prob(t),labels=list(range(n))))
            z=prob(temp)
            for cut in ([.20,.25,.30,.35,.4,.45] if n==3 else [0]):
                pred=np.where(z[:,0]>=cut,0,z.argmax(1)) if cut else z.argmax(1)
                acc,f1,rec=summarize(va.y,pred)
                results.append(dict(kind=tag,boost=boost,cutoff=cut,accuracy=acc,macro_f1=f1,recall_0=rec))
                models.append(dict(kind=tag,width=width,idf=idf,coef=coef,bias=bias.tolist(),temp=temp,hosts=freq,cutoff=cut,strength=1.5))
            print(task,tag,boost,results[-1],flush=True)
    # Random forest as additional comparator, not eligible for compact linear export.
    rf=RandomForestClassifier(n_estimators=40,min_samples_leaf=3,n_jobs=2,random_state=SEED).fit(X,tr.y)
    forest=summarize(va.y,rf.predict(V))
    best=max(range(len(results)),key=lambda i:(results[i]['macro_f1']+.15*results[i]['recall_0'] if n==3 else results[i]['accuracy']+results[i]['macro_f1']))
    print('selected',results[best],'RF',forest,flush=True)
    report=dict(validation=results,forest=forest,selected=results[best],
            counts=[{k:int(v) for k,v in x.source.value_counts().items()} for x in parts],
            classes=[np.bincount(x.y,minlength=n).tolist() for x in parts])
    return models[best],report

def tune_intent(result,report,va):
    from public_model import decisions
    trials=[]
    for strength in (0,.2,.45,.7,1):
        result['halaman']['intent']=strength
        m=d.deployed('halaman',result)
        pred,_=decisions(m,list(va.x),list(va.domain))
        acc,f1,_=summarize(va.y,pred)
        trials.append(dict(strength=strength,accuracy=acc,macro_f1=f1))
    report['intent']=trials
    result['halaman']['intent']=max(trials,key=lambda v:v['accuracy']+v['macro_f1'])['strength']

if __name__=='__main__':
    import sys
    cache=Path('private/splits.joblib')
    import joblib
    if '--cached' in sys.argv:
        splits,sources=joblib.load(cache)
    else:
        splits={k:prepare(k) for k in d.LABELS}
        joblib.dump((splits,sources),cache)
    result={}
    report={}
    for task in d.LABELS:
        result[task],report[task]=fit_public(task,splits[task])
    from local_language import local_fit
    result['indonesia'],report['indonesia_cv']=local_fit(splits['pesan'][0])
    tune_intent(result,report,splits['halaman'][1])
    Path('public_weights.json').write_text(json.dumps(result,separators=(',',':')))
    report['sources']=sources
    Path('public_validation.json').write_text(json.dumps(report,indent=1))
