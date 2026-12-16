"""Session scoring. Self-reports and simulated examples are always kept separate."""
from pathlib import Path
from sklearn.metrics import log_loss
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder

THRESHOLD = .50
FOLLOW_UP_SECONDS = 30
APPS = ('social','video','news','messaging')


def doom_pipeline(model):
    prep=ColumnTransformer([('num',StandardScaler(),['duration_min','scrolls_per_min','unplanned_open','minutes_since_break']),('app',OneHotEncoder(handle_unknown='ignore'),['app_type'])])
    return Pipeline([('prep',prep),('model',model)])


def simulate(N=1500,seed=42):
    rng = np.random.default_rng(seed)
    doom = pd.DataFrame({
        'duration_min': rng.gamma(2.1, 10, N).clip(1, 120).round(1),
        'scrolls_per_min': rng.gamma(2, 8, N).clip(0, 80).round(1),
        'unplanned_open': rng.binomial(1, .45, N),
        'minutes_since_break': rng.gamma(2, 9, N).clip(0, 120).round(1),
        'app_type': rng.choice(['social','video','news','messaging'], N)
    })
    z = (-2.8 + .045*doom.duration_min + .055*doom.scrolls_per_min + .85*doom.unplanned_open
         + .018*doom.minutes_since_break + .4*doom.app_type.isin(['social','news']) + rng.normal(0,.6,N))
    doom['label'] = np.where(rng.random(N) < 1/(1+np.exp(-z)), 'doomscrolling','normal')
    X = doom.drop(columns='label'); y = doom.label
    return X,y


def train_scroll():
    X,y=simulate()
    Xtr,Xtemp,ytr,ytemp = train_test_split(X,y,test_size=.30,random_state=42,stratify=y)
    Xv,Xte,yv,yte = train_test_split(Xtemp,ytemp,test_size=.5,random_state=42,stratify=ytemp)

    candidates = {
        'Majority baseline': DummyClassifier(strategy='most_frequent'),
        'Random Forest': RandomForestClassifier(n_estimators=120, min_samples_leaf=8,
                                                random_state=42, n_jobs=2),
        'Logistic Regression': LogisticRegression(max_iter=1000)
    }
    models = {k: doom_pipeline(v).fit(Xtr,ytr) for k,v in candidates.items()}
    validation = {k: f1_score(yv,m.predict(Xv),average='macro') for k,m in models.items()}
    losses = {k:log_loss(yv,m.predict_proba(Xv),labels=m.classes_) for k,m in models.items()}
    winner = min(losses,key=losses.get)
    model = models[winner]
    pred = model.predict(Xte)
    prob = model.predict_proba(Xte)[:,list(model.classes_).index('doomscrolling')]
    alerts = np.where(prob>=THRESHOLD,'doomscrolling','normal')
    stats = dict(source='synthetic',validation_log_loss=losses, split=[len(Xtr),len(Xv),len(Xte)],
                 validation_macro_f1=validation, winner=winner,
                 test_accuracy=accuracy_score(yte,pred),
                 test_macro_f1=f1_score(yte,pred,average='macro'),
                 reminder_threshold=THRESHOLD, order=['normal','doomscrolling'])
    stats['reminder_matrix'] = confusion_matrix(yte,alerts,labels=stats['order']).tolist()
    return model, stats



def inputs(duration,speed,unplanned,since_break,app):
    if not (all(type(x) in (float,int) for x in (duration,speed,since_break))
            and 1 <= duration <= 120 and 0 <= speed <= 80 and 0 <= since_break <= 120
            and app in APPS and type(unplanned) is bool):
        raise ValueError('Periksa rentang input sesi.')
    return dict(duration_min=duration,scrolls_per_min=speed,unplanned_open=int(unplanned),
                minutes_since_break=since_break,app_type=app)


def check_session(model,duration,speed,unplanned,since_break,app,limit=None):
    row = pd.DataFrame([inputs(duration,speed,unplanned,since_break,app)])
    if limit is not None and (type(limit) is not int or not 1<=limit<=120):
        raise ValueError('Batas waktu harus 1–120 menit.')
    score = float(model.predict_proba(row)[0,list(model.classes_).index('doomscrolling')])
    over = limit is not None and duration>=limit
    remind = over or score>=THRESHOLD
    if over:
        advice='Batas waktu pilihanmu tercapai. Mau jeda 2 menit?'
    elif remind:
        advice='Masih sesuai tujuan awal? Coba jeda 2 menit jika sudah kebablasan.'
    else:
        advice='Belum ada pengingat.'
    return dict(score=score,remind=remind,advice=advice,limit_reached=over,
                followup=FOLLOW_UP_SECONDS if remind and app in ('social','video') and duration>=15 else 0)


def personal_model(records):
    """Local, single-user history in insertion order. No predicted labels."""
    if len(records)<60:
        return None,dict(n=len(records),status='collecting')
    df=pd.DataFrame(records)
    y=df.pop('label')
    if not y.isin(['normal','doomscrolling']).all():
        raise ValueError('Label tidak valid')
    n=int(.75*len(df))
    if any(min(part.value_counts().reindex(['normal','doomscrolling'],fill_value=0))<k
           for part,k in [(y[:n],10),(y[n:],5)]):
        return None,dict(n=len(records),status='need_both_classes')
    model=doom_pipeline(LogisticRegression(C=.5,max_iter=1000))
    model.fit(df.iloc[:n],y[:n])
    future=y[n:]
    pred=model.predict(df.iloc[n:])
    score=f1_score(future,pred,average='macro')
    recall=float((pred[future.to_numpy()=='doomscrolling']=='doomscrolling').mean())
    accepted=score>=.70 and recall>=.70
    info=dict(n=len(records),status='personal' if accepted else 'validation_low',
              validation_size=len(future),macro_f1=float(score),recall=recall)
    if accepted:
        model.fit(df,y)
        return model,info
    return None,info
