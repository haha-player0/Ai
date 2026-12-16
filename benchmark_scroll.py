"""Recreate legacy and current alerts on identical synthetic sessions."""
import numpy as np
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from scrolling import simulate,doom_pipeline,train_scroll,THRESHOLD

if __name__=='__main__':
    x,y=simulate()
    tr,_,yt,_=train_test_split(x,y,test_size=.30,random_state=42,stratify=y)
    old=doom_pipeline(RandomForestClassifier(n_estimators=120,min_samples_leaf=8,random_state=42,n_jobs=2)).fit(tr,yt)
    new,stats=train_scroll()
    for size,seed in [(10000,20261217),(50000,19643)]:
        x,y=simulate(size,seed)
        truth=y=='doomscrolling'
        print('Synthetic',size,seed)
        for key,m,t in [('old',old,.65),('old-50',old,.50),('new',new,THRESHOLD)]:
            pred=m.predict_proba(x)[:,list(m.classes_).index('doomscrolling')]>=t
            print(key,'accuracy, precision, recall',*[round(f(truth,pred),5) for f in (accuracy_score,precision_score,recall_score)])
            print(confusion_matrix(truth,pred))
