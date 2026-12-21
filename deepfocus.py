"""DeepFocus. Training runs locally unless explicitly executed in a cloud notebook."""
from signals import enrich, safeguard, immediate_change
from edge import extra
from public_model import make_public,representation,decisions,english
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, cohen_kappa_score
from sklearn.model_selection import StratifiedGroupKFold, GroupShuffleSplit
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_union, make_pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import LinearSVC

U, P, N = 'Urgen', 'Penting–tunda', 'Tidak penting'
E, W, V, S, B, O = ('Pendidikan dan referensi', 'Pekerjaan dan produktivitas',
                    'Streaming', 'Feed sosial dan video pendek', 'Belanja', 'Lainnya')
LABELS = {'pesan':[U,P,N], 'halaman':[E,W,V,S,B,O]}
MODES = ['Belajar','Riset','Nonton','Istirahat']
SEED = 42
BASE = {'gw':'saya','gue':'saya','gak':'tidak','yg':'yang','skrg':'sekarang',
        'bsk':'besok','tlp':'telepon','pls':'tolong','udh':'sudah','utk':'untuk'}
STOP = set('yang dan di ke dari untuk pada dengan ini itu adalah'.split())
CLOCK = r'\b(?:[01]?\d|2[0-3])[:.]\d{2}\b'
LINK = r'https?://\S+|www\.\S+|\S+@\S+|@[\w.]+|\b[\w.-]+\.(?:com|id|net|org|io|co|edu)(?:/\S*)?'
FIELDS = 'text domain group register label_a label_b final priority consent'.split()

def host(domain):
    value = urlsplit('//'+str(domain).strip().lower().split('://')[-1]).hostname or ''
    return value.removeprefix('www.')

def clean(text, lex, names=()):
    s = re.sub(LINK, ' tautan ',str(text).lower())
    for name in names:
        if name.strip():
            s = re.sub(r'(?<!\w)'+re.escape(name.strip().lower())+r'(?!\w)',' nama ',s)
    s = re.sub(CLOCK, ' penandajam ', s)
    s = re.sub(r'\+?\d[\d -]{5,}\d|\d+', ' angka ',s)
    s = ' '.join(lex.get(w,w) for w in re.findall(r'\w+',s))
    s = s.replace('hari ini','hariini')
    return ' '.join(w for w in s.split() if w not in STOP)

def features(texts):
    return np.array([[int(t in s.split()) for t in ['hariini','besok','penandajam','sekarang']]
                     for s in texts],dtype=float)

def vectorizer():
    return make_union(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),
                      TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True),
                      FunctionTransformer(features))

def demo(task):
    examples = {
      U:'tolong telepon sekarang|ada darurat di rumah|segera masuk rapat|deadline hari ini jam 10:00|butuh bantuan secepatnya|urgent server mati|jemput sekarang juga|buruan kelas sudah mulai|tolong segera konfirmasi|ujian dimulai sekarang|cepat respon darurat|akses terputus tolong cek sekarang|last call masuk kelas|batas hari ini jam 14.30|segera hubungi panitia|tolong cek sekarang|urgent perlu persetujuan|darurat butuh bantuan|sekarang giliran presentasi|telepon balik segera',
      P:'besok kumpul tugas|jadwal rapat minggu depan|baca materi nanti|cek laporan besok|undangan seminar kampus|tolong review kalau sempat|catatan kelas kemarin|agenda kuliah besok|pengumuman beasiswa|jadwal presentasi baru|materi kuis besok|draft proposal kelompok|gabung diskusi lusa|revisi makalah minggu depan|rencana rapat besok|bahan praktikum nanti|review proposal nanti|jadwal ujian bulan depan|undangan rapat|form evaluasi kuliah',
      N:'promo gratis ongkir|voucher diskon|lihat meme lucu|ada like baru|flash sale hari ini|diskon akhir pekan|promo cashback|rekomendasi film|follow akun baru|kamu dapat hadiah|video lucu banget|cek promo terbaru|gratis kupon belanja|like postingan baru|main game yuk|koleksi sepatu baru|hadiah spesial pelanggan|diskon tiket konser|rekomendasi lagu|meme hari ini',
      E:'materi kuliah|jurnal fisika|tutorial python|referensi algoritma|kuliah statistik|belajar matematika|modul praktikum|tutorial jaringan|artikel ilmiah|belajar bahasa',
      W:'dokumen proyek|papan tugas|kalender tim|rapat kerja|spreadsheet anggaran|tugas tim|editor dokumen|agenda proyek|email kantor|ruang kerja',
      V:'film terbaru|serial drama|live konser|episode pilihan|stream pertandingan|film keluarga|trailer bioskop|stream musik|serial komedi|nonton film',
      S:'feed teman|shorts lucu|reels viral|video pendek|beranda sosial|postingan teman|feed terbaru|shorts tren|video viral|reels pilihan',
      B:'beli sepatu|keranjang belanja|checkout tas|diskon laptop|toko buku|belanja online|beli ponsel|katalog produk|harga diskon|toko elektronik',
      O:'cuaca lokal|peta kota|resep sup|jadwal kereta|prakiraan cuaca|layanan publik|peta jalan|resep kue|status penerbangan|rute bus'}
    sites = {E:'wikipedia.org scholar.google.com youtube.com', W:'docs.google.com notion.so office.com',
             V:'netflix.com youtube.com twitch.tv', S:'instagram.com tiktok.com youtube.com',
             B:'shopee.co.id tokopedia.com lazada.co.id', O:'maps.google.com bmkg.go.id example.org'}
    rows=[]
    for k,label in enumerate(LABELS[task]):
        for i,title in enumerate(examples[label].split('|')):
            for j,prefix in enumerate(['','Info ','Update ']):
                domain = '' if task=='pesan' else sites[label].split()[(i+j)%3]
                rows.append([prefix+title,domain,f'{k}-{i}','demo',label,label,label,0,0])
    return pd.DataFrame(rows,columns=FIELDS)

def templates(folder):
    folder.mkdir(exist_ok=True,parents=True)
    for task in LABELS:
        path=folder/(task+'.csv')
        if not path.exists():
            pd.DataFrame(columns=FIELDS).to_csv(path,index=False)

def prepare_sms(source, output):
    """Export a private annotation sheet. Never guess the urgency of normal SMS."""
    df=pd.read_csv(source,sep=None,engine='python',dtype=str).fillna('')
    df.columns=df.columns.str.strip().str.lower()
    text=next(c for c in ['teks','text','sms','teks sms','pesan'] if c in df)
    y=df['label'].str.strip().str.lower()
    mapping={'0':'','normal':'','1':N,'2':N,'promo':N,'penipuan':N,'promosi':N}
    if not y.isin(mapping).all(): raise ValueError('Periksa label SMS')
    sheet=pd.DataFrame({'text':df[text].map(lambda s:clean(s,BASE)), 'final':y.map(mapping),'seed_label':y.map(mapping)})
    sheet['group']=['sms-'+str(i) for i in sheet.index]
    sheet['register']='sms'
    sheet.drop_duplicates('text').reindex(columns=FIELDS+['seed_label']).to_csv(output,index=False,mode='x')

def load_data(task,folder=None):
    lex=BASE.copy()
    names=[]
    if folder is None:
        df=demo(task)
    else:
        kamus=pd.read_csv(folder/'kamus.csv',dtype=str).dropna(subset=['slang','formal'])
        lex.update(zip(kamus.slang.str.lower(),kamus.formal.str.lower()))
        if (folder/'names.txt').exists(): names=(folder/'names.txt').read_text(encoding='utf8').splitlines()
        df=pd.read_csv(folder/(task+'.csv'),dtype=str).fillna('')
        if not len(df) or not df.consent.eq('1').all(): raise ValueError('Data kosong atau persetujuan belum lengkap')
        for key in ['label_a','label_b']:
            if not df[key].isin(LABELS[task]).all(): raise ValueError('Periksa anotasi '+key)
        kappa=cohen_kappa_score(df.label_a,df.label_b)
        print(task,'Cohen kappa',round(kappa,3))
        if not kappa>=.70: raise ValueError('Selaraskan pedoman dan ulangi anotasi')
        df['final']=df.final.where(df.final.ne('') | df.label_a.ne(df.label_b),df.label_a)
    if folder:
        agree=df.label_a.eq(df.label_b)
        if (agree & df.final.ne(df.label_a)).any():
            raise ValueError('Periksa konflik final dan konsensus anotator')
    df['source']='responden' if folder else 'demo'
    if task=='pesan' and folder and (folder/'sms.csv').exists():
        sms=pd.read_csv(folder/'sms.csv',dtype=str).fillna('')
        seed=sms.get('seed_label',pd.Series('',index=sms.index))
        if not seed.isin(['',N]).all() or not sms.loc[seed.eq(N),'final'].eq(N).all():
            raise ValueError('Periksa label awal promosi dan penipuan')
        sms['seeded']=seed.eq(N)
        normal=sms.loc[~sms.seeded]
        if len(normal):
            if not normal[['label_a','label_b']].isin(LABELS[task]).all().all():
                raise ValueError('Dua anotasi dibutuhkan untuk SMS normal')
            if (normal.label_a.eq(normal.label_b)&normal.final.ne(normal.label_a)).any():
                raise ValueError('Label SMS bertentangan dengan konsensus')
            if len(normal)>1 and not cohen_kappa_score(normal.label_a,normal.label_b)>=.70:
                raise ValueError('Kappa SMS normal kurang dari 0,70 atau tidak terdefinisi')
        df=pd.concat([df,sms.assign(source='sms')],ignore_index=True)
    if not df.final.isin(LABELS[task]).all() or df.group.str.strip().eq('').any():
        raise ValueError('Lengkapi final dan group, termasuk SMS normal')
    df['domain']=df.domain.map(host) if task=='halaman' else ''
    if task=='halaman' and df.domain.eq('').any(): raise ValueError('Domain kosong')
    df['x']=[(clean(t,lex,names)+' '+h).strip() for t,h in zip(df.text,df.domain)]
    if df.x.eq('').any() or df.groupby('x').final.nunique().max()>1:
        raise ValueError('Teks kosong atau duplikat dengan label berbeda')
    # Duplicate inputs must not separate related template groups across partitions.
    if folder and df.groupby('x').group.nunique().max()>1:
        raise ValueError('Gabungkan grup templat yang memiliki input identik sebelum split')
    df=df.drop_duplicates('x').reset_index(drop=True)
    df['plain']=df.x
    df['x']=df.x.map(enrich)
    return df,lex

def partition(df,seed=SEED):
    # Group holdout candidates are ranked solely by class balance and size.
    def take(frame,fraction):
        labels=frame.final.unique()
        best=None
        for a,b in GroupShuffleSplit(150,test_size=fraction,random_state=seed).split(frame,groups=frame.group):
            train,hold=frame.iloc[a],frame.iloc[b]
            if min(train.final.nunique(),hold.final.nunique())!=len(labels): continue
            error=(hold.final.value_counts()/frame.final.value_counts()-fraction).abs().mean()
            if best is None or error<best[0]: best=(error,train,hold)
        if not best: raise ValueError('Tambah kelompok independen untuk tiap kelas')
        return best[1:]
    current=df[df.source!='sms']
    rest,test=take(current,.15)
    train,val=take(rest,.15/.85)
    extra=df[(df.source=='sms') & ~df.group.isin(set(val.group)|set(test.group))]
    train=pd.concat([train,extra],ignore_index=True)
    assert not (set(train.group)&set(val.group) or set(train.group)&set(test.group) or set(test.group)&set(val.group))
    print('Train / validasi / uji',len(train),len(val),len(test),'termasuk SMS train',len(extra))
    return train,val,test

def rule(task,text,priority=False):
    if task=='pesan':
        if priority or re.search(r'deadline|urgent|hariini|darurat|segera',text): return U
        return P if re.search(r'rapat|kuliah|tugas|besok|jadwal',text) else N
    h=text.split()[-1]
    for key,domains in [(S,['tiktok.com','instagram.com']),(V,['youtube.com','netflix.com']),
                        (B,['shopee.co.id','tokopedia.com']),(E,['wikipedia.org','scholar.google.com']),
                        (W,['docs.google.com','office.com'])]:
        if any(h==d or h.endswith('.'+d) for d in domains): return key
    return O

def scores(model,X):
    if hasattr(model,'predict_proba'): return model.predict_proba(X)
    # Relative margin scores, not calibrated probabilities.
    z=model.decision_function(X)
    p=np.exp(z-z.max(axis=1,keepdims=True))
    return p/p.sum(axis=1,keepdims=True)

def decide(p,classes,threshold):
    y=classes[p.argmax(axis=1)].copy()
    if U in classes:
        y[p[:,list(classes).index(U)]>=threshold]=U
    return y

def report(task,y,pred):
    labels=LABELS[task]
    r=classification_report(y,pred,labels=labels,output_dict=True,zero_division=0)
    m={'accuracy':float(np.mean(np.asarray(y)==pred)),'macro_f1':r['macro avg']['f1-score']}
    if task=='pesan': m.update(recall=r[U]['recall'],precision=r[U]['precision'])
    order=labels+sorted(set(pred)-set(labels))
    return m,{'classes':r,'order':order,'matrix':confusion_matrix(y,pred,labels=order).tolist()}

def train(task,folder=None,out=Path('results'),*,final_test=False):
    if final_test and (not folder or (out/(task+'_final.json')).exists()):
        raise ValueError('Uji final membutuhkan data responden baru dan belum dievaluasi')
    df,lex=load_data(task,folder)
    tr,va,te=partition(df)
    labels=LABELS[task]
    if any(set(split.final)!=set(labels) for split in (tr,va,te)):
        raise ValueError('Setiap split harus memuat semua kelas')
    candidates={'Naive Bayes':[MultinomialNB(alpha=a) for a in [.2,1]],
                'Logistic Regression':[LogisticRegression(C=c,max_iter=1000) for c in [1,5]],
                'Linear SVM':[LinearSVC(C=c,random_state=SEED) for c in [.3,1]],
                'Random Forest':[RandomForestClassifier(n_estimators=60,min_samples_leaf=k,random_state=SEED) for k in [1,2]]}
    folds=list(StratifiedGroupKFold(5,shuffle=True,random_state=SEED).split(tr,tr.final,tr.group))
    if any(tr.iloc[a].final.nunique()!=len(labels) for a,b in folds):
        raise ValueError('Jumlah grup per kelas belum cukup untuk 5 fold')
    blocks=[]
    for a,b in folds:
        vec=vectorizer()
        blocks.append((vec.fit_transform(tr.x.iloc[a]),tr.final.iloc[a],vec.transform(tr.x.iloc[b]),tr.final.iloc[b]))
    # Augment the demo fit after grouped cross-validation. Do not mix with field records.
    fit=tr
    if folder is None:
        augmentation=pd.DataFrame([
            (enrich((clean(text,lex)+' '+domain).strip()),labels[k])
            for k,text,domain in extra(task)],columns=['x','final'])
        if augmentation.x.duplicated().any() or set(augmentation.x)&set(df.x):
            raise ValueError('Duplikat augmentasi')
        fit=pd.concat([tr,augmentation],ignore_index=True)
    models={}
    cv={}
    from sklearn.metrics import f1_score
    for name,options in candidates.items():
        values=[]
        for clf in options:
            values.append(float(np.mean([f1_score(yb,clone(clf).fit(xa,ya).predict(xb),
                           labels=labels,average='macro',zero_division=0) for xa,ya,xb,yb in blocks])))
        best=options[int(np.argmax(values))]
        cv[name]={'options':[str(x) for x in options],'scores':values,'selected':str(best)}
        models[name]=make_pipeline(vectorizer(),best).fit(fit.x,fit.final)
    selection=[]
    thresholds={}
    for name,model in models.items():
        p=scores(model,va.x)
        trials=[]
        for threshold in ([.33,.30,.25,.20,.15,.10] if task=='pesan' else [1.]):
            m,_=report(task,va.final,decide(p,model.classes_,threshold))
            rec=m.get('recall',1.)
            trials.append((min(rec,.90),m['macro_f1'] if task=='pesan' else m['accuracy'],threshold))
        r,f,t=max(trials)
        thresholds[name]=t
        selection.append((r,f,name))
    # Ties on validation are resolved by grouped training CV, never by test scores.
    winner=max(selection,key=lambda v:(v[0],v[1],max(cv[v[2]]['scores'])))[2]
    model=models[winner]
    if folder and not final_test:
        out.mkdir(parents=True,exist_ok=True)
        (out/(task+'.json')).write_text(json.dumps(dict(source='responden',cv=cv,
          validation=selection,thresholds=thresholds,winner=winner,target_real=None,
          status='FINAL_NOT_EVALUATED'),indent=2),encoding='utf8')
        return models[winner],thresholds[winner],lex
    predictions={'Mayoritas':DummyClassifier().fit(tr.x.to_numpy()[:,None],tr.final).predict(te.x.to_numpy()[:,None]),
                 'Aturan':np.array([rule(task,x,str(pr)=='1') for x,pr in zip(te.plain,te.priority)])}
    for name,est in models.items():
        bundle=(est,thresholds[name],lex)
        predictions[name]=np.array([predict(bundle,r.text,r.domain)[0] for r in te.itertuples()])
    rows={}
    details={}
    for name,pred in predictions.items():
        rows[name],details[name]=report(task,te.final,pred)
    by_register={}
    for style,mask in te.groupby('register').indices.items():
        by_register[style]=dict(n=len(mask),**report(task,te.final.iloc[mask],predictions[winner][mask])[0])
    result=(model,thresholds[winner],lex)
    elapsed=[]
    for row in te.itertuples():
        start=time.perf_counter()
        predict(result,row.text,row.domain)
        elapsed.append((time.perf_counter()-start)*1000)
    m=rows[winner]
    metric='macro_f1' if task=='pesan' else 'accuracy'
    evaluation={'source':'responden' if folder else 'demo sintetis','order':labels,'cv':cv,
                'validation':selection,'winner':winner,'thresholds':thresholds,'test':rows,
                'details':details,'register':by_register,'p95_ms':float(np.percentile(elapsed,95)),
                'max_ms':max(elapsed),'delta_rules':m[metric]-rows['Aturan'][metric],
                'target_real':None}
    out.mkdir(parents=True,exist_ok=True)
    evaluation['proposal_metrics_met']=bool(m[metric]>=.85 and m.get('recall',1)>=.90 and max(elapsed)<=1000)
    evaluation['n_test']=len(te)
    evaluation['above_rule']=evaluation['delta_rules']>0
    evaluation['inference_under_1s']=max(elapsed)<=1000
    evaluation['split']=[len(tr),len(va),len(te)]
    dest=out/(task+('_final.json' if final_test else '.json'))
    with dest.open('x' if final_test else 'w',encoding='utf8') as f:
        json.dump(evaluation,f,ensure_ascii=False,indent=2)
    print(task,winner,'ambang',result[1],'p95 (ms)',round(evaluation['p95_ms'],2))
    print(pd.DataFrame(rows).T.round(3).to_string())
    print('Baris aktual, kolom prediksi:',labels)
    print(np.array(details[winner]['matrix']))
    return result

def candidate_specs():
    base=Path(__file__).resolve().parent
    specs=json.loads((base/'public_weights.json').read_text())
    specs.update(json.loads((base/'context_weights.json').read_text()))
    return specs


def deployed(task,specs=None):
    return make_public(task,LABELS[task],specs)


def predict(bundle,text,domain=''):
    if len(bundle)==2:
        h=host(domain) if bundle[1] is None else ''
        x=representation(text,h,clean,BASE,enrich)
        if not x:return 'Tidak dikenal',0.
        y,score=decisions(bundle,[x],[h],[text],[domain])
        return bundle[0].labels[y[0]],float(score[0])
    model,t,lex=bundle
    x=(clean(text,lex)+' '+host(domain)).strip()
    if not x: return 'Tidak dikenal',0.
    x=enrich(x)
    if model[0].transform([x])[:,:-4].nnz==0: return 'Tidak dikenal',0.
    p=scores(model,[x])
    y=decide(p,model.classes_,t)[0]
    return str(y),float(p[0,list(model.classes_).index(y)])

def policy(task,label,score,mode,priority=False,call=False,text='',bundle=None):
    if task=='pesan':
        minimum=.55
        if bundle and len(bundle)==2 and english(clean(text,BASE)):
            minimum=max(minimum,bundle[0].hold_at)
        return 'Kirim' if priority or call or safeguard(text.lower()) or immediate_change(text.lower()) or label==U or score<minimum or mode=='Istirahat' else 'Tahan'
    if score<.55 or mode=='Istirahat': return 'Izinkan'
    if label in [S,B] or (label==V and mode!='Nonton'): return 'Blokir'
    if label==O or (mode=='Nonton' and label==W): return 'Peringatkan'
    return 'Izinkan'
