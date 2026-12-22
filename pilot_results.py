"""Validate offline paired exports. Never treat rehearsal or missing sessions as participants."""
import json,math,re,sys
from pathlib import Path
import pandas as pd
from pilot import FILE
from study import analyse,items
CONFIG=json.loads(re.search(r'const config=(.+); // fixed',FILE.read_text(encoding='utf8'))[1])
KEYS=[[1,0,2,1,0,2,1,0],[2,1,0,2,1,0,2,1]]

def check(valid,reason):
    if not valid:raise ValueError(reason)

def natural(v):
    return type(v)==int and v>=0

def rows(data):
    pid=data['id']
    check(re.fullmatch(r'P(0[1-9]|1[0-9]|20)',pid) and data['consent'] is True,'Kode atau persetujuan salah')
    check(all(data[k]==CONFIG[k if k!='protocol' else 'version'] for k in ('model','protocol')),'Versi salah')
    check(len(data['records'])==2,'Pasangan tidak lengkap')
    plan=CONFIG['plan'][int(pid[1:])-1]
    result=[]
    for i,r in enumerate(data['records']):
        enabled,lesson=(x^i for x in plan)
        check([r['enabled'],r['lesson']]==[enabled,lesson],'Urutan salah')
        check(natural(r['elapsed']) and r['elapsed']>=1200 and len(r['events'])==5,'Sesi atau paparan tidak lengkap')
        check(len(r['answers'])<=8 and all(v is None or (natural(v) and v<=2) for v in r['answers']),'Jawaban salah format')
        quiz=sum(a==b for a,b in zip(r['answers'],KEYS[lesson]))
        check(quiz==r['quiz'],'Skor tidak cocok')
        check(len(r['sus'])==(10 if enabled else 0) and all(natural(v) and 1<=v<=5 for v in r['sus']+[r['distraction']]),'Skala salah')
        check(all(natural(r[k]) for k in ['hidden','reloads','digest','switches']),'Hitungan tidak valid')
        for e,s in zip(r['events'],CONFIG['scenes'][lesson]):
            expected=s['action'] if enabled else ('Izinkan' if s['domain'] else 'Kirim')
            check(e['at']==s['at'] and e['action']==expected and s['at']<=e['received']<1200,'Log tidak cocok')
            check(e['ack'] is None or e['received']<=e['ack']<=1201,'Respons tidak valid')
            check(natural(e['attempts']) and natural(e['opens']) and e['opens']<=e['attempts'] and (s['domain'] or not e['attempts']),'Log halaman salah')
        check(r['switches']==sum(e['opens'] for e in r['events']),'Jumlah kunjungan berbeda')
        urgent=r['events'][3]
        missed=urgent['ack'] is None
        result.append(dict(id=pid,period=i+1,condition='deepfocus' if enabled else 'control',
            consent=1,switches=r['switches'],quiz=quiz,distraction=r['distraction'],lesson=lesson,
            urgent_seconds=round(min(1200,1200 if missed else urgent['ack'])-urgent['at'],2),
            missed=missed,tab_hidden=r['hidden'],reloads=r['reloads'],digest=r['digest'],
            delayed=sum(e['received']-e['at']>2 or e['hidden'] for e in r['events']),
            unanswered=8-sum(a is not None for a in r['answers']),**dict(zip(items,r['sus']))))
    return result

def collect(folder):
    records=[]
    for path in sorted(folder.glob('*.json')):
        try:records.extend(rows(json.loads(path.read_text(encoding='utf-8-sig'))))
        except (KeyError,IndexError,ValueError,TypeError) as ex:raise ValueError(f'{path.name} perlu diperiksa ({ex})') from ex
    check(records,'Belum ada JSON peserta')
    df=pd.DataFrame(records)
    check(not df.duplicated(['id','period']).any(),'Ada kode peserta ganda')
    return df

if __name__=='__main__':
    folder=Path('private/pilot')
    folder.mkdir(parents=True,exist_ok=True)
    try:
        df=collect(folder)
        print('Pasangan lengkap',df.id.nunique())
        print(df.groupby('condition')[['missed','delayed','reloads','tab_hidden','unanswered']].sum())
        if df.id.nunique()>=10:analyse(df)
        else:print('Deskriptif saja. Minimal 10 pasangan untuk analisis terencana.')
        df.to_csv(folder/'hasil.csv',index=False)
        print('Ringkasan tersimpan di private/pilot/hasil.csv')
    except ValueError as e:sys.exit(str(e))
