"""Randomized counterbalanced order and paired analysis, no identifying fields."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

path=Path('private/study.csv')
measures=['switches','quiz','urgent_seconds','distraction']
items=['sus'+str(i) for i in range(1,11)]

def plan(n):
    if not 10<=n<=20: raise ValueError('Gunakan 10–20 peserta')
    path.parent.mkdir(exist_ok=True)
    order=np.random.default_rng().permutation(np.arange(n)%2)
    rows=[]
    for i,first in enumerate(order):
        for j in [0,1]:
            rows.append([f'P{i+1:02}',j+1,['control','deepfocus'][(first+j)%2]])
    pd.DataFrame(rows,columns=['id','period','condition']).reindex(
        columns=['id','period','condition','consent']+measures+items).to_csv(path,index=False,mode='x')

def analyse(data=None):
    if data is None:data=pd.read_csv(path)
    if not data.consent.eq(1).all(): raise ValueError('Periksa persetujuan')
    if not 10<=data.id.nunique()<=20 or len(data)!=2*data.id.nunique(): raise ValueError('Periksa pasangan')
    if set(data.condition)!={'control','deepfocus'} or set(data.period)!={1,2}:
        raise ValueError('Kondisi atau periode tidak sesuai')
    if data.duplicated(['id','condition']).any() or data.duplicated(['id','period']).any():
        raise ValueError('Setiap peserta harus menyelesaikan kedua kondisi secara bergantian')
    if abs((data.period.eq(1)&data.condition.eq('control')).sum()*2-data.id.nunique())>1:
        raise ValueError('Urutan kondisi tidak seimbang')
    for metric in measures:
        a=data.pivot(index='id',columns='condition',values=metric)
        delta=a.deepfocus-a.control
        if not np.isfinite(delta).all(): raise ValueError('Lengkapi data pasangan')
        p=1. if delta.eq(0).all() else wilcoxon(delta,alternative='two-sided').pvalue
        print(metric,'median selisih DeepFocus − kontrol',delta.median(),'p',p)
    x=data.loc[data.condition=='deepfocus',items].astype(float)
    if not x.isin(range(1,6)).all().all(): raise ValueError('SUS harus 1–5')
    sus=((x.iloc[:,::2]-1).sum(axis=1)+(5-x.iloc[:,1::2]).sum(axis=1))*2.5
    print('Median SUS DeepFocus',sus.median())

if __name__=='__main__':
    if len(sys.argv)>1: plan(int(sys.argv[1]))
    else: analyse()
