"""Single fixed-seed synthetic check, independent of development seeds. No field labels."""
from evaluate import metrics
from scrolling import train_scroll,simulate
import json
from pathlib import Path
from activity import decide,CATALOG

if __name__=='__main__':
    model,_=train_scroll()
    x,y=simulate(50000,741901)
    score=model.predict_proba(x)[:,list(model.classes_).index('doomscrolling')]
    classes=['normal','doomscrolling']
    results={'synthetic_only':True,'seed':741901,
             'model':metrics(y.to_list(),[classes[int(p>=.5)] for p in score],classes)}
    for profile in ('student','worker'):
        pred=[]
        truth=[]
        checks=0
        for row in x.itertuples():
            if row.app_type not in ('video','social'):continue
            platform='YouTube' if row.app_type=='video' else 'Instagram'
            data=dict(platform=platform,profile=profile,intent='unknown',activity=CATALOG[platform][0],
                      speed=row.scrolls_per_min,duration=row.duration_min,unplanned=bool(row.unplanned_open))
            p=score[row.Index]
            outcome=decide(data,dict(score=p,remind=p>=.50,limit_reached=False,followup=0))['action']
            truth.append(y[row.Index])
            pred.append(classes[int(outcome=='risk')])
            checks+=outcome=='check'
        results[profile]=dict(metrics(truth,pred,classes),checks=checks)
    Path('results').mkdir(exist_ok=True)
    Path('results/frozen.json').write_text(json.dumps(results,indent=2))
    for key in ['model','student','worker']:
        row=results[key]
        print(key,row['n'],row['accuracy'],row['classes']['doomscrolling'],row.get('checks'))
