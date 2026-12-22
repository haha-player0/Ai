"""Read the same numeric webpage network as the MV3 worker. No pickle at runtime."""
from pathlib import Path
from functools import lru_cache
import json
import numpy as np
from sklearn.utils import murmurhash3_32
from sklearn.feature_extraction.text import TfidfVectorizer
from public_model import unpack,representation
from context_features import route
import deepfocus as d

@lru_cache(maxsize=1)
def parameters():
    src=(Path(__file__).parent/'extension/page_data.js').read_text()
    config=json.loads(src.removeprefix('const PAGE_NET=').strip().removesuffix(';'))
    tables=[]
    for (keys,idf),(an,span) in zip(config['vocab'],[('word',(1,2)),('char_wb',(3,5))]):
        reader=TfidfVectorizer(analyzer=an,ngram_range=span).build_analyzer()
        tables.append((reader,{k:i for i,k in enumerate(keys)},np.array(idf)))
    return tables,list(map(unpack,config['weights'])),config['bias'],config['temperature']

def page(title,url):
    tables,weights,bias,temp=parameters()
    text=(representation(title,d.host(url),d.clean,d.BASE,d.enrich)+' '+route(url)).strip()
    if not text:return 'Tidak dikenal',0.
    vec=[]
    for reader,index,idf in tables:
        x=np.zeros(len(index))
        for token in reader(text):
            k=index.get(abs(murmurhash3_32(token)))
            if k is not None:x[k]+=1
        x[x>0]=1+np.log(x[x>0])
        x*=idf
        vec.append(x/(np.linalg.norm(x) or 1.))
    x=np.concatenate(vec)
    for j,(layer,b) in enumerate(zip(weights,bias)):
        x=x@layer+b
        if j<len(weights)-1:x=np.tanh(x)
    k=int(x.argmax())
    return d.LABELS['halaman'][k],float(1/np.exp((x-x[k])/temp).sum())

def advise(bundle,title,url,mode):
    host=d.host(url)
    if host not in ('youtube.com','facebook.com','instagram.com','tiktok.com') and sum(bundle[0].hosts.get(host,[]))>=3:
        return (*d.predict(bundle,title,url),False)
    label,score=page(title,url)
    decision=d.policy('halaman',label,score,mode)
    if decision=='Blokir':
        old,p=d.predict(bundle,title,url)
        if d.policy('halaman',old,p,mode)!='Blokir':
            return old,p,True
    return label,score,False
