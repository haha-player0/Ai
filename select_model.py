"""Select the delivery trade-off and route blending strictly on validation."""
from redesign import *
from public_model import english


def tune(specs,task,v):
    grid=([.55,.575,.6,.625,.65,.675,.70,.725,.75,.775,.8,.85,.9] if task=='pesan' else [0,.15,.3,.5,.7,1])
    trials=[]
    if task=='pesan':
        model=d.deployed(task,specs)
        y,s=decisions(model,list(v.x),list(v.domain),list(v.text))
        en=np.array([english(d.clean(t,d.BASE)) for t in v.text])
        sent=np.array([d.policy(task,d.LABELS[task][i],sc,'Belajar',text=t)=='Kirim' for i,sc,t in zip(y,s,v.text)])
        for h in grid:
            actual=v.y.to_numpy()==0
            pred=sent | (en & (s<h))
            trials.append(dict(hold_at=h,recall=pred[actual].mean(),false_alarm=pred[~actual].mean(),accuracy=(pred==actual).mean()))
        best=max(trials,key=lambda r:(min(r['recall'],.95),r['accuracy']))
        specs[task]['hold_at']=best['hold_at']
    else:
        for strength in grid:
            specs[task]['path_strength']=strength
            model=d.deployed(task,specs)
            y,s=decisions(model,list(v.x),list(v.domain),list(v.text),list(v.url))
            cm=confusion_matrix(v.y,y,labels=range(6))
            acc=(v.y==y).mean()
            f1=f1_score(v.y,y,average='macro')
            loss=cm[:2,2:5].sum()/cm[:2].sum()
            trials.append(dict(path_strength=strength,accuracy=acc,macro_f1=f1,objective=(acc+f1)/2-.25*loss))
        best=max(trials,key=lambda r:r['objective'])
        specs[task]['path_strength']=best['path_strength']
    print(task,best,flush=True)
    return dict(selected=best,trials=trials)

if __name__=='__main__':
    specs=json.loads((ROOT/'candidate.json').read_text())
    assert specs['pesan']['style']=='speech'
    report=json.loads(Path('redesign_validation.json').read_text())
    refined,stats=json.loads((ROOT/'pass2.json').read_text())
    specs.update(refined)
    report.update(stats)
    for task in d.LABELS:
        tr,v,_=data(task)
        report[task]['policy']=tune(specs,task,v)
    overlay={k:v for k,v in specs.items() if k!='indonesia' or v.get('style')!='base'}
    Path('context_weights.json').write_text(json.dumps(overlay,separators=(',',':')))
    (ROOT/'frozen.json').write_text(json.dumps(specs,separators=(',',':')))
    Path('redesign_validation.json').write_text(json.dumps(report,indent=1))
