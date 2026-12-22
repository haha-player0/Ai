"""Local web demo. Bind only to loopback and never log request bodies."""
import json
import math
import sqlite3
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4
import deepfocus as df
import activity
from page_inference import advise
use_page_net=False

db=sqlite3.connect('focus.sqlite')
db.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, session TEXT, seconds REAL, mode TEXT, task TEXT, label TEXT, score REAL, action TEXT, correction TEXT)')
sessions={}
feed_session=activity.FeedSession()

def process(data):
    now=time.monotonic()
    op=data['op']
    if op=='scroll':
        return feed_session.apply(data,now)
    if op=='clear_scroll':
        if data.get('confirm') is not True: raise ValueError()
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='scroll_samples'").fetchone():
            with db: db.execute('DELETE FROM scroll_samples')
        return dict(cleared=True)
    if op=='start':
        duration=int(data['minutes'])
        mode=data['mode']
        if mode not in df.MODES or not 1<=duration<=180: raise ValueError()
        budget=int(data.get('break_minutes',5))
        if not 0<=budget<=180:raise ValueError()
        sid=uuid4().hex
        sessions[sid]=dict(start=now,end=now+duration*60,mode=mode,pause=0,budget=budget*60,breaks=[])
        return dict(sid=sid)
    sid=data['sid']
    s=sessions[sid]
    if op in ('end','resume') and s['pause']>now:
        s['breaks'][-1][1]=now-s['start']
        s['pause']=0
    if op=='end': s['end']=min(s['end'],now)
    elapsed=min(now,s['end'])-s['start']
    spent=sum(max(0,min(elapsed,b)-a) for a,b in s['breaks'])
    budget=max(0,s['budget']-spent)
    if op=='break':
        if now>=s['end'] or s['mode']=='Istirahat' or now<s['pause'] or not budget: raise ValueError()
        s['pause']=min(s['end'],now+budget)
        s['breaks'].append([elapsed,s['pause']-s['start']])
    mode='Istirahat' if now<s['pause'] else s['mode']
    if op=='correct':
        row=db.execute('SELECT task,action FROM events WHERE id=? AND session=?',(data['id'],sid)).fetchone()
        if not row or data['value'] not in df.LABELS[row[0]]+['Override']: raise ValueError()
        if data['value']=='Override' and (row[0]!='halaman' or row[1]=='Izinkan'):raise ValueError()
        db.execute('UPDATE events SET correction=? WHERE id=?',(data['value'],data['id']))
        db.commit()
        return dict(saved=True)
    result={}
    if op in df.LABELS:
        if now>=s['end']: raise ValueError()
        text=data['text'].strip()
        domain=data.get('domain','').strip() if op=='halaman' else ''
        if not text or (op=='halaman' and not df.host(domain)): raise ValueError()
        guarded=False
        if use_page_net and op=='halaman':
            label,score,guarded=advise(models[op],text,domain,mode)
        else:
            label,score=df.predict(models[op],text,domain)
        action=df.policy(op,label,score,mode,data.get('priority'),data.get('call'),text,models[op])
        key=uuid4().hex
        db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)',(key,sid,now-s['start'],mode,op,label,score,action,''))
        db.commit()
        reason=('Pengaman halaman' if guarded else 'Istirahat' if mode=='Istirahat' else
                'Panggilan' if op=='pesan' and data.get('call') else
                'Kontak prioritas' if op=='pesan' and data.get('priority') else
                'Skor rendah' if score<.55 else
                'Pengaman urgensi' if op=='pesan' and action=='Kirim' and label!=df.U else
                'Kebijakan '+mode)
        result=dict(reason=reason,id=key,label=label,score=score,action=action,options=df.LABELS[op])
    if op in ['status','end','break','resume']:
        elapsed=min(now,s['end'])-s['start']
        rows=db.execute('SELECT seconds,action,mode FROM events WHERE session=? ORDER BY seconds',(sid,)).fetchall()
        actions=[r[1] for r in rows]
        hits=[r[0] for r in rows if r[1] in ['Kirim','Blokir','Peringatkan']]
        start=0
        longest=0
        if s['mode']!='Istirahat':
            for a,b in s.get('breaks',[])+[[elapsed,elapsed]]:
                edges=[start]+[x for x in hits if start<x<a]+[a]
                longest=max(longest,max(y-x for x,y in zip(edges,edges[1:])))
                start=b
        result=dict(budget=math.ceil(budget),outside=actions.count('Blokir')+actions.count('Peringatkan'),left=max(0,int(s['end']-now+.999)),pause=max(0,int(min(s['pause'],s['end'])-now+.999)),
                    mode=mode,held=actions.count('Tahan'),sent=actions.count('Kirim'),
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
        if self.headers.get('Host')!='127.0.0.1:8765': return self.send_error(404)
        if self.path=='/uji':
            from pilot import FILE
            return self.reply(FILE.read_bytes(),'text/html')
        if self.path!='/':return self.send_error(404)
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
    source='Data responden' if folder else 'Model eksperimen · Data publik'
    if '--candidate' in sys.argv and folder:raise SystemExit('Pilih satu varian')
    candidate=df.candidate_specs() if '--candidate' in sys.argv else None
    if candidate:source='Kandidat eksperimen · Belum lolos validasi'
    models={t:(df.train(t,folder) if folder else df.deployed(t,candidate)) for t in df.LABELS}
    use_page_net=(Path(__file__).parent/'extension/page_data.js').is_file() and folder is None and candidate is None and '--baseline' not in sys.argv
    if use_page_net:source='Pesan standar · Halaman neural dengan pengaman'
    print('Buka http://127.0.0.1:8765',flush=True)
    HTTPServer(('127.0.0.1',8765),Handler).serve_forever()
