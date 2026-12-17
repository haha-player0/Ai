"""Second pass. Refit with coverage of all six validation classes and tune Indonesian speech features."""
from redesign import data,fit,features,ROOT
from local_language import local_fit
import json
from pathlib import Path

def refine():
    tr,v,_=data('halaman')
    assert v.y.nunique()==6
    model,table=fit(tr,v,'halaman')
    table.update(train=len(tr),validation=len(v),train_sources=tr.source.value_counts().to_dict(),support=v.y.value_counts().to_dict())
    return model,table

def language(train):
    tr=train[train.source!='forum'].copy()
    alternatives=[]
    for style in ['base','speech']:
        rows=tr.copy()
        rows['x']=features(tr,'pesan',style)
        spec,r=local_fit(rows)
        spec['style']=style
        alternatives.append((spec,dict(style=style,trials=r)))
    selected=max(alternatives,key=lambda a:(min(.90,a[0]['recall']),a[0]['macro_f1']))[0]
    return selected,dict(selected=selected['style'],cv=[r for _,r in alternatives])

if __name__=='__main__':
    page,info=refine()
    train=data('pesan')[0]
    local,cv=language(train)
    print('local',local['style'],local['macro_f1'],local['recall'],flush=True)
    out=dict(halaman=page,indonesia=local)
    (ROOT/'pass2.json').write_text(json.dumps([out,dict(halaman=info,indonesia=cv)]))
