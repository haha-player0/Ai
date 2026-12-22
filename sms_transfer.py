"""Transfer diagnostic. Existing Indonesian training corpus, no claim of independent deployment."""
from sklearn.model_selection import StratifiedGroupKFold
from research_eval import *
from respondent_data import groups,sanitize


def run():
    train,v,_,_=inputs()
    ext=pd.read_csv(ROOT/'sms.csv',keep_default_na=False)
    assert set(ext.seed_label)=={'',d.N}
    ext['sample_id']=['id-%04d'%i for i in range(len(ext))]
    ext['source_label']=np.where(ext.seed_label==d.N,'spam','ham')
    ext['text']=ext.text.map(sanitize)
    ext['k']=ext.text.map(key)
    conflict=ext.groupby('k').source_label.transform('nunique')>1
    ext=ext[~conflict & ~ext.k.isin(set(pd.concat([train,v]).text.map(key))) & ext.k.ne('')].drop_duplicates('k').reset_index(drop=True)
    ext['group']=groups(list(ext.k))
    truth=ext.source_label.to_numpy()
    def classify(a,b):
        vec=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,min_df=2)),
                         ('char',TfidfVectorizer(ngram_range=(3,5),sublinear_tf=True,min_df=2,analyzer='char_wb'))])
        X=vec.fit_transform(a.text)
        m=LinearSVC(C=1,class_weight='balanced',random_state=2026).fit(X,(a.source_label=='spam').astype(int))
        return np.where(scores(m,vec.transform(b.text))>=-.25,'spam','ham')
    def evaluate(p):
        out=metrics(list(truth),list(p),['ham','spam'])
        hits=out.pop('_hits')
        out['error_ids']=[k for k,h in zip(ext.sample_id,hits) if not h]
        return out
    report={'uci_only':evaluate(classify(train,ext))}
    folds=list(StratifiedGroupKFold(5,shuffle=True,random_state=2026).split(ext,truth,ext.group))
    for label,base in [('local',train.iloc[:0]),('mixed',train)]:
        p=np.empty(len(ext),dtype=object)
        for a,b in folds:
            assert set(ext.iloc[a].group).isdisjoint(ext.iloc[b].group)
            p[b]=classify(pd.concat([base,ext.iloc[a]]),ext.iloc[b])
        report[label]=evaluate(p)
    for k,r in report.items():print(k,r['accuracy'],r['macro']['f1'],r['matrix'])
    Path('sms_transfer.json').write_text(json.dumps(report,indent=1))

if __name__=='__main__':run()
