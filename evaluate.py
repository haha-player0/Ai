"""Evaluate frozen predictions. No automatic deployment or publication of personal data."""
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from scipy.stats import binomtest
import deepfocus as d
import activity
import scrolling


def metrics(truth, pred, labels):
    n=len(truth)
    if not n or len(pred)!=n or set(truth)-set(labels):
        raise ValueError('Target atau panjang tidak sesuai')
    order=list(labels)+sorted(set(pred)-set(labels))
    cm=confusion_matrix(truth,pred,labels=order)
    tp=np.diag(cm)
    fn=cm.sum(1)-tp
    fp=cm.sum(0)-tp
    correct=int(tp.sum())
    def rate(a,b):
        return float(a/b) if b else None
    def pack(values):
        p,r,f,_=values
        return dict(precision=float(p),recall=float(r),f1=float(f))
    macro=pack(precision_recall_fscore_support(truth,pred,labels=labels,average='macro',zero_division=0))
    per={}
    for i,k in enumerate(labels):
        per[k]=dict(n=int(tp[i]+fn[i]),fp=int(fp[i]),fn=int(fn[i]),
                    fpr=rate(fp[i],n-tp[i]-fn[i]),fnr=rate(fn[i],tp[i]+fn[i]),
                    precision=rate(tp[i],tp[i]+fp[i]),recall=rate(tp[i],tp[i]+fn[i]),
                    f1=rate(2*tp[i],2*tp[i]+fp[i]+fn[i]))
    return dict(_hits=[int(a==b) for a,b in zip(truth,pred)],n=n,correct=correct,accuracy=correct/n,macro=macro,classes=per,
                order=order,matrix=cm.tolist(),unknown=sum(p not in labels for p in pred),
                iid_interval95=list(binomtest(correct,n).proportion_ci()))


def text_eval(task,bundle,rows):
    truth,pred,actions,target=[],[],[],[]
    for row in rows:
        label,score=d.predict(bundle,row['text'],row.get('domain',''))
        mode=row.get('mode','Belajar')
        truth.append(row['final'])
        pred.append(label)
        actions.append(d.policy(task,label,score,mode,row.get('priority')=='1',row.get('call')=='1',row['text']))
        target.append(row.get('expected') or d.policy(task,row['final'],1.,mode))
    names=['Kirim','Tahan'] if task=='pesan' else ['Izinkan','Blokir','Peringatkan']
    return dict(model=metrics(truth,pred,d.LABELS[task]),action=metrics(target,actions,names),
        urgent_held=sum(y==d.U and p=='Tahan' for y,p in zip(truth,actions)),
        productive_blocked=sum(y in (d.E,d.W) and p=='Blokir' for y,p in zip(truth,actions)))


def scroll_eval(model,rows):
    truth,pred,actions=[],[],[]
    checks=0
    for row in rows:
        # Never show the model a user's final intention or response.
        data=dict(profile=row['profile'],platform=row['platform'],activity=row['activity'],
                  duration=int(row['duration']),speed=int(row['speed']),unplanned=row['unplanned']=='1',
                  intent='unknown')
        app=activity.validate(data)
        result=scrolling.check_session(model,min(data['duration'],120),data['speed'],
              data['unplanned'],min(int(row['since_break']),120),app)
        action=activity.decide(data,result)['action']
        truth.append(row['final'])
        pred.append('lost' if result['remind'] else 'aligned')
        actions.append('lost' if action=='risk' else 'aligned')
        checks+=action=='check'
    return dict(model=metrics(truth,pred,['aligned','lost']),
                action=metrics(truth,actions,['aligned','lost']),checks=checks)


def challenge():
    from challenge import CASES,PAGES
    return {task:text_eval(task,d.train(task),rows) for task,rows in [
      ('pesan',[dict(text=t,final=k) for k,v in CASES.items() for t in v]),
      ('halaman',[dict(text=t,domain=h,final=d.LABELS['halaman'][k]) for k,t,h in PAGES])]}


if __name__=='__main__':
    report=challenge()
    for item in report.values():
        for key in ['model','action']:item[key].pop('_hits')
    Path('results/challenge.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    for task,result in report.items():
        print(task,[(k,result[k]['accuracy']) for k in ('model','action')])
    from challenge import ROUTING
    rows=[dict(text=t,final=k) for k,v in ROUTING.items() for t in v]
    followup=text_eval('pesan',d.train('pesan'),rows)
    for k in ('model','action'):followup[k].pop('_hits')
    Path('results/routing.json').write_text(json.dumps(followup,indent=2),encoding='utf8')
    print('Fresh routing',followup['model']['correct'],followup['action']['matrix'])
