"""Fit a second Indonesian register expert. Only development records enter this module."""
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import f1_score, recall_score
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from public_model import pack,unpack,transform,encoded


def local_fit(tr):
    tr=tr[tr.source!='forum'].reset_index(drop=True)
    # Constrain repeated SMS templates to the same fold.
    groups=[g if src=='anchor' else 'sms:'+' '.join(t.split()[:4]) for g,src,t in zip(tr.group,tr.source,tr.text)]
    # The independent augmented sentences are not variants of one another.
    groups=[('example'+str(i) if g=='extra' else g) for i,g in enumerate(groups)]
    raw=encoded(tr.x,2048)
    y=tr.y.to_numpy()
    splits=list(StratifiedGroupKFold(5,shuffle=True,random_state=705).split(raw,y,groups))
    def fit(a,tag):
        mat=raw[a]
        idf=pack(np.log((len(a)+1)/(mat.getnnz(axis=0)+1))+1)
        X=transform(mat,unpack(idf))
        w=np.where(tr.source.to_numpy()[a]=='sms',.14,1.)
        model={'LR':LogisticRegression(C=5,max_iter=300),'SVM':LinearSVC(C=.6,random_state=74),
               'NB':MultinomialNB(alpha=.2)}[tag].fit(X,y[a],sample_weight=w)
        if tag=='NB':coef,bias=model.feature_log_prob_,model.class_log_prior_
        else:coef,bias=model.coef_,model.intercept_
        return dict(kind=tag,width=2048,idf=idf,coef=pack(coef-coef.mean(axis=0)),bias=bias.tolist(),temp=1.,hosts={},cutoff=.33,strength=0)
    trials=[]
    for tag in ['LR','SVM','NB']:
        z=np.zeros((len(y),3))
        for a,b in splits:
            cfg=fit(a,tag)
            z[b]=transform(raw[b],unpack(cfg['idf']))@unpack(cfg['coef']).T+cfg['bias']
        from sklearn.metrics import log_loss
        def prob(temp):
            prob=np.exp((z-z.max(axis=1,keepdims=True))/temp)
            return prob/prob.sum(axis=1,keepdims=True)
        temp=min([.35,.5,.75,1,1.5,2,3],key=lambda t:log_loss(y,prob(t)))
        for cutoff in [.2,.25,.3,.33]:
            p=prob(temp)
            out=np.where(p[:,0]>=cutoff,0,p.argmax(1))
            recall=recall_score(y,out,labels=[0],average='macro')
            f1=f1_score(y,out,average='macro')
            trials.append(dict(kind=tag,macro_f1=float(f1),recall=float(recall),temp=temp,cutoff=cutoff))
    best=max(trials,key=lambda t:(min(t['recall'],.9),t['macro_f1']))
    return dict(fit(np.arange(len(y)),best['kind']),**best),trials
