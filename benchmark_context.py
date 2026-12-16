"""Stress-test the live decision function. No respondent labels are inferred."""
from collections import Counter
from sklearn.metrics import confusion_matrix, precision_score, recall_score, accuracy_score
import activity
import scrolling

if __name__=='__main__':
    model,_=scrolling.train_scroll()
    x,y=scrolling.simulate(50000,19643)
    # Restrict to social/video and assign one matching feed per category.
    x=x[x.app_type.isin(['social','video'])]
    truth=y.loc[x.index]=='doomscrolling'
    scores=model.predict_proba(x)[:,list(model.classes_).index('doomscrolling')]
    for profile in ('student','worker'):
        actions=[]
        for row,score in zip(x.itertuples(),scores):
            platform='Instagram' if row.app_type=='social' else 'YouTube'
            data=dict(profile=profile,platform=platform,activity=activity.CATALOG[platform][0],
                      intent='unknown',duration=row.duration_min,speed=row.scrolls_per_min,
                      unplanned=bool(row.unplanned_open))
            result=dict(score=score,limit_reached=False,remind=score>=scrolling.THRESHOLD,followup=0)
            actions.append(activity.decide(data,result)['action'])
        print(profile,len(actions),Counter(actions))
        for key,pred in [('model',scores>=scrolling.THRESHOLD),('risk',[a=='risk' for a in actions])]:
            print(key,'accuracy precision recall',accuracy_score(truth,pred),precision_score(truth,pred),
                  recall_score(truth,pred),confusion_matrix(truth,pred).tolist())
