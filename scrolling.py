"""Synthetic scrolling pilot, independent of focus mode and respondent training."""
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

THRESHOLD = .65
APPS = ('social','video','news','messaging')


def doom_pipeline(model):
    prep=ColumnTransformer([('num',StandardScaler(),['duration_min','scrolls_per_min','unplanned_open','minutes_since_break']),('app',OneHotEncoder(handle_unknown='ignore'),['app_type'])])
    return Pipeline([('prep',prep),('model',model)])


def train_scroll():
    rng = np.random.default_rng(42)
    N = 1500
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
    winner = max(validation,key=validation.get)
    model = models[winner]
    pred = model.predict(Xte)
    prob = model.predict_proba(Xte)[:,list(model.classes_).index('doomscrolling')]
    alerts = np.where(prob>=THRESHOLD,'doomscrolling','normal')
    stats = dict(source='synthetic', split=[len(Xtr),len(Xv),len(Xte)],
                 validation_macro_f1=validation, winner=winner,
                 test_accuracy=accuracy_score(yte,pred),
                 test_macro_f1=f1_score(yte,pred,average='macro'),
                 reminder_threshold=THRESHOLD, order=['normal','doomscrolling'])
    stats['reminder_matrix'] = confusion_matrix(yte,alerts,labels=stats['order']).tolist()
    return model, stats


def check_session(model,duration,speed,unplanned,since_break,app):
    if not (1 <= duration <= 120 and 0 <= speed <= 80 and 0 <= since_break <= 120
            and app in APPS and type(unplanned) is bool):
        raise ValueError('Periksa rentang input sesi.')
    row = pd.DataFrame([dict(duration_min=duration,scrolls_per_min=speed,
                             unplanned_open=int(unplanned),minutes_since_break=since_break,
                             app_type=app)])
    score = float(model.predict_proba(row)[0,list(model.classes_).index('doomscrolling')])
    return dict(score=score,remind=score>=THRESHOLD,
                advice='Coba jeda 2 menit.' if score>=THRESHOLD else 'Lanjutkan sesi.')
