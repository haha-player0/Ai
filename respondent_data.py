"""Public research samples. Never import these proxy rows into the respondent holdout."""
import csv, hashlib, json, random, re
from pathlib import Path
from urllib.parse import unquote
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components, maximum_bipartite_matching
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import HashingVectorizer
import deepfocus as d

ROOT=Path('private')
SEED=12222026
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def key(x):return ' '.join(re.findall(r'\w+',d.clean(x,d.BASE).lower()))

def sanitize(t):
    t=re.sub(r'https?://\S+|www\.\S+|\S+@\S+|\b[\w.-]+\.(?:com|org|net|co\.uk|uk|io)\S*',' LINK ',t,flags=re.I)
    t=re.sub(r'(?<!\w)\+?\d[\d ().-]{4,}\d(?!\w)',' NUMBER ',t)
    t=re.sub(r'\b(?=\w*[a-z])(?=\w*\d)\w{6,}\b',' CODE ',t,flags=re.I)
    return ' '.join(t.split())

def groups(text):
    # Fixed hashing for duplicate detection only. No fit on holdout.
    X=HashingVectorizer(analyzer='char_wb',ngram_range=(3,5),alternate_sign=False,n_features=2**20).transform(text)
    blocks=[]
    for i in range(0,len(text),160):
        z=X[i:i+160]@X.T
        z.data=(z.data>=.78).astype(float)
        z.eliminate_zeros()
        blocks.append(z)
    from scipy.sparse import vstack
    return connected_components(vstack(blocks),directed=False)[1]

def partition(df):
    rng=random.Random(SEED)
    # Allocate whole groups before fitting. Sizes are independent of labels.
    sizes=df.groupby('group').size().to_dict()
    ids=list(sizes)
    rng.shuffle(ids)
    used={}
    for part,target in [('test',1500),('validation',700)]:
        for g in ids:
            if g not in used and sizes[g]<=target:
                used[g]=part
                target-=sizes[g]
            if not target:break
        assert target==0
    return df.group.map(used).fillna('train')

def sms():
    raw=[line.rstrip('\r\n').split('\t') for line in (ROOT/'uci_sms.tsv').read_text().splitlines() if line]
    assert len(raw)==5574
    df=pd.DataFrame(raw,columns=['source_label','text'])
    assert set(df.source_label)=={'ham','spam'}
    df.text=df.text.map(sanitize)
    df['k']=df.text.map(key)
    bad=df.groupby('k').source_label.transform('nunique')>1
    df=df[~bad & df.k.ne('')].drop_duplicates('k').copy()
    df['group']=groups(list(df.k))
    df['split']=partition(df)
    df=df.sample(frac=1,random_state=SEED).reset_index(drop=True)
    df['sample_id']=['sms-%04d'%i for i in range(1,len(df)+1)]
    assert df.groupby('group').split.nunique().max()==1
    return df[['sample_id','text','source_label','group','split']],int(bad.sum())

def pages():
    from challenge import PAGES
    from edge import extra
    previous=list(pd.read_json(ROOT/'web.json').title)+list(pd.read_json(ROOT/'routes.json').title)
    previous+=list(d.demo('halaman').text)+[v[1] for v in list(PAGES)+list(extra('halaman'))]
    seen=set(map(key,previous))
    pairs={}
    rows=list(csv.reader((ROOT/'wikivisits.tsv').open(),delimiter='\t'))
    assert len(rows)==6000
    random.Random(SEED).shuffle(rows)
    for line,player,_,_,path,rating in rows:
        steps=path.split(';')
        for pos,title in enumerate(steps[1:-1],1):
            if title=='<' or title in (steps[0],steps[-1]):continue
            t=unquote(title).replace('_',' ').strip()
            k=key(t)
            if k and k not in seen:pairs.setdefault((player,k),t)
    ids={p:i for i,p in enumerate(dict.fromkeys(p for p,k in pairs))}
    titles={k:i for i,k in enumerate(dict.fromkeys(k for p,k in pairs))}
    u,v=zip(*[(ids[p],titles[k]) for p,k in pairs])
    M=csr_matrix((np.ones(len(u)),(u,v)),shape=(len(ids),len(titles)))
    matches=maximum_bipartite_matching(M,perm_type='column')
    picked=[t for (p,k),t in pairs.items() if matches[ids[p]]==titles[k]]
    random.Random(SEED+1).shuffle(picked)
    assert len(picked)>=1200,len(picked)
    out=pd.DataFrame({'sample_id':['wiki-%04d'%n for n in range(1,1201)],'title':picked[:1200],
                      'source':'Wikispeedia','domain_proxy':'en.wikipedia.org','category_proxy':d.E})
    return out,len(picked)

if __name__=='__main__':
    df,bad=sms()
    w,n=pages()
    for name,frame in [('messages_1500',df[df.split=='test']),('sms_development',df[df.split!='test']),('visits_1200',w)]:
        # Escape spreadsheet formula prefixes without changing training features.
        frame=frame.copy()
        if 'text' in frame:
            frame['text']=frame.text.map(lambda t:"'"+t if t.startswith(("'",'=', '+','-','@')) else t)
        frame.to_csv(ROOT/(name+'.csv'),index=False)
    stats=dict(seed=SEED,raw_sms=5574,conflicting_sms=bad,sms_split=df.groupby('split').source_label.value_counts().unstack().to_dict('index'),
               sms_groups=int(df.group.nunique()),paths=6000,matched_pairs=n,pages=len(w),
               sha256={f:sha(ROOT/f) for f in ['messages_1500.csv','sms_development.csv','visits_1200.csv','uci_sms.tsv','wikivisits.tsv']})
    Path('research_manifest.json').write_text(json.dumps(stats,indent=2))
    print(stats)
