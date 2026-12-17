"""Binary action experiment. Both evaluation cohorts have already been inspected."""
from redesign import *
from transfer import forums
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion


def action_stats(y,p):
    cm=confusion_matrix(y,p,labels=[0,1])
    tn,fp,fn,tp=map(int,cm.ravel())
    return dict(accuracy=(tn+tp)/len(y),recall=tp/(tp+fn),false_alarm=fp/(fp+tn),held=fn,
                macro_f1=float(f1_score(y,p,average='macro')),matrix=cm.tolist())

def experiment():
    tr,v,prev=parts=data('pesan')
    other,_=forums(parts)
    vec=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=4,sublinear_tf=True,max_features=45000)),
                      ('char',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),sublinear_tf=True,min_df=10,max_features=30000))])
    mat=vec.fit_transform(features(tr,'pesan','speech'))
    V=vec.transform(features(v,'pesan','speech'))
    trials=[]
    candidates=[]
    for c in (.25,1.,4.):
        for w in (1,3):
            m=LogisticRegression(C=c,class_weight={0:1.,1:w},max_iter=200).fit(mat,(tr.y==0).astype(int))
            scores=m.predict_proba(V)[:,1]
            for threshold in np.arange(.05,.91,.05):
                stats=action_stats(v.y==0,scores>=threshold)
                trials.append(dict(C=c,weight=w,threshold=threshold,**stats))
                candidates.append(m)
    result={'trials':trials}
    for label,objective in [('quality',lambda t:t['macro_f1']),('safety',lambda t:(min(.95,t['recall']),t['macro_f1']))]:
        best=max(range(len(trials)),key=lambda j:objective(trials[j]))
        row=trials[best]
        result[label]=dict(selected=row)
        for name,frame in [('old_diagnostic',prev),('second_diagnostic',other)]:
            X=vec.transform(features(frame,'pesan','speech'))
            risk=candidates[best].predict_proba(X)[:,1]
            result[label][name]=action_stats(frame.y==0,risk>=row['threshold'])
        print(label,result[label],flush=True)
    Path('delivery_diagnostic.json').write_text(json.dumps(result,indent=1))

if __name__=='__main__':experiment()
