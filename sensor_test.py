"""Fault injection. Reference is a known sequence at source, never a human test."""
from activity import FeedSession
from evaluate import metrics
import random,json
from pathlib import Path

def simulate(seed,augmented,retry=False,negative=False):
    rng=random.Random(seed)
    n=rng.randrange(10)
    sensor='Reels' if rng.random()>.10 else 'Belum diketahui'
    if negative:sensor='Feed foto' if sensor=='Reels' else 'Reels'
    backup=random.Random(75000+seed)
    s=FeedSession()
    def send(i,kind,total):
        return s.apply(dict(event=kind,platform='Instagram',activity=sensor,seq=i,item=str(total),
                            manual_total=total if augmented else None),0)
    r=send(1,'open',0)
    seq=1
    for i in range(1,n+1):
        seq+=1
        lost=rng.random()<.18
        duplicate=rng.random()<.20 if not lost else False
        if lost and (not retry or backup.random()<.18):continue
        r=send(seq,'move',i)
        if duplicate:r=send(seq,'move',i)
    return ('Allow' if negative or n<4 else 'Warn' if n<6 else 'Restrict'),r['action']

def simulate_set(extra,retry=False,negative=False):
    a,b=zip(*(simulate(i,extra,retry,negative) for i in range(2000)))
    out=dict(action=metrics(a,b,['Allow','Warn','Restrict']),
             model=metrics([int(x!='Allow') for x in a],[int(x!='Allow') for x in b],[0,1]))
    for row in out.values():row.pop('_hits')
    out['failed_seeds']=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    return out

if __name__=='__main__':
    report={k:simulate_set(flag) for k,flag in [('previous',False),('counter',True)]}
    report['retry']=simulate_set(True,True)
    report['photo_control']=simulate_set(True,True,True)
    for k,x in report.items():print(k,x['model']['accuracy'],x['action']['accuracy'],x['action']['matrix'])
    Path('sensor_simulation.json').write_text(json.dumps(report,indent=1))
