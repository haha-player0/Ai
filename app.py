"""Local web demo. Bind only to loopback and never log request bodies."""
import json
import sqlite3
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4
import deepfocus as df
import scrolling
import activity

db=sqlite3.connect('focus.sqlite')
db.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, session TEXT, seconds REAL, mode TEXT, task TEXT, label TEXT, score REAL, action TEXT, correction TEXT)')
sessions={}
db.execute('CREATE TABLE IF NOT EXISTS scroll_samples (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)')

def scroll_request(data):
    if data['op']=='clear_scroll':
        if data.get('confirm') is not True: raise ValueError()
        with db: db.execute('DELETE FROM scroll_samples')
        return dict(cleared=True)
    contextual = 'platform' in data
    if contextual:
        data['app']=activity.validate(data)
        if not 1<=data['duration']<=1440 or not 0<=data['since_break']<=1440:
            raise ValueError()
        limit=data.get('limit')
        if limit is not None and (type(limit)!=int or not 1<=limit<=1440):
            raise ValueError()
    args=[data[k] for k in ('duration','speed','unplanned','since_break','app')]
    if contextual:
        args[0]=min(120,args[0])
        args[3]=min(120,args[3])
    row=scrolling.inputs(*args)
    records=[json.loads(r[0]) for r in db.execute('SELECT payload FROM scroll_samples ORDER BY seq')]
    if data['op']=='scroll_label':
        if data.get('consent') is not True or data['label'] not in ('normal','doomscrolling'):
            raise ValueError()
        if contextual:
            row.update({k:data[k] for k in ('profile','platform','activity')})
            row['actual_duration']=data['duration']
            row['actual_since_break']=data['since_break']
        row['label']=data['label']
        with db:
            db.execute('INSERT INTO scroll_samples(payload) VALUES (?)',(json.dumps(row),))
        return dict(n=len(records)+1)
    model,info=scrolling.personal_model(records)
    result=scrolling.check_session(model if model is not None else scroll_model,*args,limit=None if contextual else data.get('limit'))
    if contextual:
        result['limit_reached']=limit is not None and data['duration']>=limit
        result=activity.decide(data,result)
    return dict(result,training=info)


def process(data):
    now=time.monotonic()
    op=data['op']
    if op in ('scroll','scroll_label','clear_scroll'):
        return scroll_request(data)
    if op=='start':
        duration=int(data['minutes'])
        mode=data['mode']
        if mode not in df.MODES or not 1<=duration<=180: raise ValueError()
        sid=uuid4().hex
        sessions[sid]=dict(start=now,end=now+duration*60,mode=mode,pause=0)
        return dict(sid=sid)
    sid=data['sid']
    s=sessions[sid]
    if op=='end': s['end']=min(s['end'],now)
    mode='Istirahat' if now<s['pause'] else s['mode']
    if op=='break':
        if now>=s['end'] or mode=='Istirahat': raise ValueError()
        s['pause']=min(s['end'],now+300)
    if op=='resume': s['pause']=0
    if op=='correct':
        row=db.execute('SELECT task FROM events WHERE id=? AND session=?',(data['id'],sid)).fetchone()
        if not row or data['value'] not in df.LABELS[row[0]]+['Override']: raise ValueError()
        db.execute('UPDATE events SET correction=? WHERE id=?',(data['value'],data['id']))
        db.commit()
    result={}
    if op in df.LABELS:
        if now>=s['end']: raise ValueError()
        text=data['text'].strip()
        domain=data.get('domain','').strip() if op=='halaman' else ''
        if not text or (op=='halaman' and not df.host(domain)): raise ValueError()
        label,score=df.predict(models[op],text,domain)
        action=df.policy(op,label,score,mode,data.get('priority'),data.get('call'),text)
        key=uuid4().hex
        db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)',(key,sid,now-s['start'],mode,op,label,score,action,''))
        db.commit()
        result=dict(id=key,label=label,score=score,action=action,options=df.LABELS[op])
    if op in ['status','end','break','resume']:
        elapsed=min(now,s['end'])-s['start']
        rows=db.execute('SELECT seconds,action,mode FROM events WHERE session=? ORDER BY seconds',(sid,)).fetchall()
        actions=[r[1] for r in rows]
        hits=[r[0] for r in rows if r[1] in ['Kirim','Blokir','Peringatkan']]
        # Break edges delimit focus intervals. Active break time does not count.
        if op=='break': s.setdefault('breaks',[]).append([now-s['start'],s['pause']-s['start']])
        if op=='resume' and s.get('breaks'): s['breaks'][-1][1]=min(now-s['start'],s['breaks'][-1][1])
        start=0
        longest=0
        if s['mode']!='Istirahat':
            for a,b in s.get('breaks',[])+[[elapsed,elapsed]]:
                edges=[start]+[x for x in hits if start<x<a]+[a]
                longest=max(longest,max(y-x for x,y in zip(edges,edges[1:])))
                start=b
        result=dict(left=max(0,int(s['end']-now+.999)),pause=max(0,int(min(s['pause'],s['end'])-now+.999)),
                    mode=s['mode'],held=actions.count('Tahan'),sent=actions.count('Kirim'),
                    longest=int(longest),fi=round(len(hits)*3600/elapsed,1) if elapsed>=60 else '—')
    return result

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path!='/' or self.headers.get('Host')!='127.0.0.1:8765': return self.send_error(404)
        self.reply(Path('index.html').read_bytes().replace(b'{{DATA}}',source.encode()).replace(b'{{CATALOG}}',json.dumps(activity.CATALOG).encode()),'text/html')
    def do_POST(self):
        if self.headers.get('Origin')!='http://127.0.0.1:8765' or self.path!='/api': return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<16384: raise ValueError()
            result=process(json.loads(self.rfile.read(n)))
        except (ValueError,KeyError,TypeError,AttributeError):
            result={'error':'Periksa input atau mulai sesi baru.'}
        self.reply(json.dumps(result).encode(),'application/json')

if __name__=='__main__':
    folder=Path('private') if '--real' in sys.argv else None
    source='Data responden' if folder else 'Demo sintetis'
    scroll_model,scroll_stats=scrolling.train_scroll()
    Path('results').mkdir(exist_ok=True)
    Path('results/scrolling.json').write_text(json.dumps(scroll_stats,indent=2),encoding='utf8')
    models={t:df.train(t,folder) for t in df.LABELS}
    print('Buka http://127.0.0.1:8765',flush=True)
    HTTPServer(('127.0.0.1',8765),Handler).serve_forever()
