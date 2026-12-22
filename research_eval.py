"""Research diagnostics only. No proxy automatically changes DeepFocus policy."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.metrics import f1_score, precision_score, recall_score
from evaluate import metrics
import deepfocus as d
from respondent_data import ROOT,sha,key
from public_model import representation,decisions
from field import clustered_interval


def inputs():
    manifest=json.loads(Path('research_manifest.json').read_text())
    parts=[]
    for name in ('sms_development','messages_1500','visits_1200'):
        f=ROOT/(name+'.csv')
        if sha(f)!=manifest['sha256'][f.name]:raise ValueError('Mismatched snapshot')
        parts.append(pd.read_csv(f,keep_default_na=False))
    dev,test,web=parts
    for x in (dev,test):x['text']=x.text.str.removeprefix("'")
    assert set(dev.split)=={'train','validation'} and set(test.split)=={'test'}
    joined=pd.concat([dev,test])
    assert joined.groupby('group').split.nunique().max()==1 and joined.text.map(key).is_unique
    assert len(test)==1500 and len(web)==1200 and web.title.map(key).is_unique
    return dev[dev.split=='train'],dev[dev.split=='validation'],test,web


def scores(m,x):
    if hasattr(m,'decision_function'):return m.decision_function(x)
    return m.predict_log_proba(x)[:,1]-m.predict_log_proba(x)[:,0]


def spam(train,val,test):
    trials=[]
    best=None
    target=(val.source_label=='spam').to_numpy()
    for mode in ['word','char','combined']:
        blocks=[('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,min_df=2)),
                ('char',TfidfVectorizer(ngram_range=(3,5),sublinear_tf=True,min_df=2,analyzer='char_wb'))]
        vec=FeatureUnion([b for b in blocks if mode in (b[0],'combined')])
        X=vec.fit_transform(train.text)
        V=vec.transform(val.text)
        for name,m in [('NB',ComplementNB(alpha=.2)),('LR',LogisticRegression(C=4,class_weight='balanced',max_iter=300)),
                       ('SVM',LinearSVC(C=1,class_weight='balanced',random_state=2026))]:
            m.fit(X,(train.source_label=='spam').astype(int))
            z=scores(m,V)
            for cut in [-.5,-.25,0,.25,.5]:
                y=z>=cut
                row=dict(features=mode,model=name,threshold=cut,macro_f1=f1_score(target,y,average='macro'),
                         spam_precision=precision_score(target,y,zero_division=0),spam_recall=recall_score(target,y),accuracy=(target==y).mean())
                trials.append(row)
                rank=(row['macro_f1'],row['spam_precision'])
                if best is None or rank>best[0]:best=rank,row,vec,m
    _,choice,vec,m=best
    y=np.where(scores(m,vec.transform(test.text))>=choice['threshold'],'spam','ham')
    out=metrics(list(test.source_label),list(y),['ham','spam'])
    hits=out.pop('_hits')
    out['template_interval95']=clustered_interval([{'participant':g} for g in test.group],hits)
    out['error_ids']=[r for r,h in zip(test.sample_id,hits) if not h]
    out['majority_accuracy']=(test.source_label=='ham').mean()
    return dict(validation=trials,selected=choice,test=out)


def probe(task,frame,specs,host=True):
    model=d.deployed(task,specs)
    domain=list(frame.domain_proxy) if task=='halaman' and host else ['']*len(frame)
    text=list(frame.title if task=='halaman' else frame.text)
    xs=[representation(t,h,d.clean,d.BASE,d.enrich) for t,h in zip(text,domain)]
    indices,s=decisions(model,xs,domain,text,domain)
    pred=[d.LABELS[task][j] if x else 'Tidak dikenal' for j,x in zip(indices,xs)]
    actions=[d.policy(task,k,float(v) if x else 0.,'Belajar',text=t,bundle=model) for k,v,t,x in zip(pred,s,text,xs)]
    result=dict(labels=pd.Series(pred).value_counts().to_dict(),actions=pd.Series(actions).value_counts().to_dict())
    if task=='halaman':
        result['reference_recall']=pred.count(d.E)/len(frame)
        result['category_disagreement']=[sid for sid,k in zip(frame.sample_id,pred) if k!=d.E]
        result['blocked']=[sid for sid,k in zip(frame.sample_id,actions) if k=='Blokir']
    else:
        result['actions_by_source_label']=pd.crosstab(frame.source_label,actions).to_dict('index')
        result['urgency_accuracy']=None
    return result

if __name__=='__main__':
    tr,v,t,w=inputs()
    result={'spam_only':spam(tr,v,t)}
    print(result['spam_only']['selected'],result['spam_only']['test']['matrix'],result['spam_only']['test']['accuracy'],flush=True)
    for name,specs in [('baseline',None),('candidate',d.candidate_specs())]:
        result[name]=dict(messages=probe('pesan',t,specs),wiki=probe('halaman',w,specs),title_only=probe('halaman',w,specs,False))
        print(name,result[name]['messages'],[(k,result[name][k]['reference_recall'],result[name][k]['actions']) for k in ['wiki','title_only']])
    Path('research_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))
