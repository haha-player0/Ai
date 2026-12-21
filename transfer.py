"""Paired external diagnostics. No fitting, thresholds or model selection here."""
from redesign import *
from evaluate import metrics
from field import clustered_interval


def forums(parts):
    f=pd.read_csv(ROOT/'other.csv')
    f['y']=np.select([f.Urgency_1_7>=5,f.Urgency_1_7>=3],[0,1],default=2)
    f['text']=f.post_text
    f['k']=f.text.map(norm)
    def family(x):return ' '.join(x.split()[:12])
    f['group']=f.k.map(family)
    old=set(pd.concat(parts).text.map(norm).map(family))
    conflicts=f.groupby('k').y.transform('nunique')>1
    overlap=f.group.isin(old)
    stats=dict(raw=len(f),conflict_rows=int(conflicts.sum()),seen_prefix=int(overlap.sum()))
    f=f[~overlap & ~conflicts & f.k.ne('')].drop_duplicates('k')
    f['domain']=f['url']=''
    f['x']=[representation(t,'',d.clean,d.BASE,d.enrich) for t in f.text]
    return f,stats


def measure(task,frame,specs):
    labels=d.LABELS[task]
    model=d.deployed(task,specs)
    pred,scores=decisions(model,list(frame.x),list(frame.domain),list(frame.text),list(frame.url))
    truth=[labels[i] for i in frame.y]
    out=[labels[i] for i in pred]
    target=[d.policy(task,label,1.,'Belajar') for label in truth]
    actions=[d.policy(task,label,score,'Belajar',text=text,bundle=model) for label,score,text in zip(out,scores,frame.text)]
    # Ensure the batch and service code paths agree.
    for j,r in enumerate(frame.iloc[:12].itertuples()):
        y,p=d.predict(model,r.text,r.url)
        assert y==out[j] and abs(p-scores[j])<1e-7
    names=['Kirim','Tahan'] if task=='pesan' else ['Izinkan','Blokir','Peringatkan']
    result=dict(model=metrics(truth,out,labels),action=metrics(target,actions,names),
                urgent_held=sum(k==d.U and a=='Tahan' for k,a in zip(truth,actions)),
                productive_blocked=sum(k in (d.E,d.W) and a=='Blokir' for k,a in zip(truth,actions)))
    grouped=[{'participant':g} for g in frame.group]
    for name in ('model','action'):
        m=result[name]
        m.pop('iid_interval95')
        m['group_bootstrap95']=clustered_interval(grouped,m['_hits'])
    errors={}
    for j,(t,p,a,b) in enumerate(zip(truth,out,target,actions)):
        if t!=p or a!=b:errors.setdefault(f'{t} → {p} | {a} → {b}',[]).append(j)
    result['errors_by_position']=errors
    return result


def paired(task,frame,old,new):
    before=measure(task,frame,old)
    after=measure(task,frame,new)
    diff={}
    for k in ['model','action']:
        a=np.array(before[k].pop('_hits'))
        b=np.array(after[k].pop('_hits'))
        diff[k]=dict(improved=int((a<b).sum()),regressed=int((a>b).sum()))
    print(task,len(frame),frame.group.nunique(),diff)
    for r in [before,after]:
        print(r['model']['accuracy'],r['model']['macro'],r['action']['accuracy'],r['action']['matrix'],r['urgent_held'],r['productive_blocked'])
    return dict(previous=before,candidate=after,changes=diff,groups=int(frame.group.nunique()))


if __name__=='__main__':
    old=json.loads(Path('public_weights.json').read_text())
    new=json.loads((ROOT/'frozen.json').read_text())
    result=dict(weights_sha256=digest(ROOT/'frozen.json'),baseline_sha256=digest('public_weights.json'),
                sources={f:digest(ROOT/f) for f in ('other.csv','routes.json','Stanford.csv','web.json','sms.csv')})
    for task in d.LABELS:
        parts=data(task)
        if task=='pesan':
            test,result['forum_audit']=forums(parts)
        else:
            tr,va,test=parts
            used=pd.concat([tr,va])
            assert set(used.text.map(norm)).isdisjoint(test.text.map(norm))
            assert set(used.domain).isdisjoint(test.domain)
            assert set(used.group).isdisjoint(test.group)
        assert test.y.nunique()==len(d.LABELS[task])
        result[task]=paired(task,test,old,new)
    Path('transfer_test.json').write_text(json.dumps(result,indent=1,ensure_ascii=False))
