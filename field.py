"""Prospective external evaluation. Never train on the incoming cohort."""
import csv
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter
import numpy as np
from sklearn.metrics import cohen_kappa_score
import deepfocus as d
from evaluate import text_eval,scroll_eval
import activity

ROOT=Path('private/field')
BASE='participant group consent'
SCHEMA={'pesan':BASE+' text label_a label_b final mode priority call expected',
        'halaman':BASE+' text domain label_a label_b final mode expected',
        'scroll':BASE+' platform activity events final expected'}


def init():
    ROOT.mkdir(exist_ok=True,parents=True)
    for key,cols in SCHEMA.items():
        path=ROOT/(key+'.csv')
        if path.exists() and key=='scroll':
            with path.open(encoding='utf-8-sig') as f:
                reader=csv.reader(f)
                if next(reader,None)!=cols.split():
                    if any(reader):
                        raise ValueError('Arsipkan data scrolling lama sebelum inisialisasi')
                    path.unlink()
        if not path.exists():
            with path.open('x',newline='',encoding='utf8') as f:
                csv.writer(f).writerow(cols.split())


def check(rows,task):
    if not rows: raise ValueError('Data kosong')
    seen=set()
    for row in rows:
        if any(not row.get(k,'').strip() for k in SCHEMA[task].split()) or row['consent']!='1':
            raise ValueError('Kolom wajib atau izin belum lengkap')
        if task=='scroll':
            activity.validate(row)
            if row['final'] not in ('0','1') or row['expected'] not in ('Allow','Warn','Restrict'):
                raise ValueError('Label atau tindakan tidak valid')
            if (row['final']=='0') != (row['expected']=='Allow'):
                raise ValueError('Rekonsiliasi label dan tindakan rujukan')
            if row['events']!='open' and any(c not in 'mgad' for c in row['events']):
                raise ValueError('Periksa urutan event')
            key=(row['participant'],row['group'])
        else:
            if any(row[k] not in d.LABELS[task] for k in ('label_a','label_b','final')):
                raise ValueError('Label tidak sesuai')
            if row['label_a']==row['label_b']!=row['final']:
                raise ValueError('Label bertentangan dengan konsensus')
            valid_actions={'pesan':{'Kirim','Tahan'},'halaman':{'Izinkan','Blokir','Peringatkan'}}
            if row['expected'] not in valid_actions[task]:
                raise ValueError('Tindakan rujukan tidak sah')
            if row['mode'] not in d.MODES or any(row[k] not in ('0','1') for k in ('priority','call') if k in row):
                raise ValueError('Mode atau prioritas tidak sesuai')
            key=(d.clean(row['text'],d.BASE),d.host(row.get('domain','')))
            if not key[0] or (task=='halaman' and not key[1]): raise ValueError('Input kosong')
        if key in seen: raise ValueError('Duplikat, audit grup sebelum evaluasi')
        seen.add(key)
    if task!='scroll':
        kappa=cohen_kappa_score([r['label_a'] for r in rows],[r['label_b'] for r in rows])
        if not kappa>=.70: raise ValueError('Kesepakatan anotator belum memadai')
        from challenge import CASES,PAGES,ROUTING
        from edge import extra
        examples=[(r.text,r.domain) for r in d.demo(task).itertuples()]
        examples.extend((t,h) for _,t,h in extra(task))
        examples.extend([(t,'') for exampleset in (CASES,ROUTING) for v in exampleset.values() for t in v] if task=='pesan' else [(t,h) for _,t,h in PAGES])
        if seen & {(d.clean(t,d.BASE),d.host(h)) for t,h in examples}:
            raise ValueError('Tumpang tindih dengan contoh pengembangan. Audit sebelum menilai.')
    if {r['final'] for r in rows}!=set(d.LABELS.get(task,['0','1'])):
        raise ValueError('Belum mencakup semua kelas')


def clustered_interval(rows,correct,seed=731):
    # Resample whole participant clusters, preserving event counts.
    ids,idx=np.unique([r['participant'] for r in rows],return_inverse=True)
    if len(ids)<2: return None
    hits=np.bincount(idx,weights=correct)
    sizes=np.bincount(idx)
    rng=np.random.default_rng(seed)
    draws=[]
    for _ in range(2000):
        sample=rng.integers(0,len(ids),len(ids))
        draws.append(float(hits[sample].sum()/sizes[sample].sum()))
    return np.quantile(draws,[.025,.975]).tolist()


def review(task,result,rows):
    """Always keep an independent review. No automatic approval of a release."""
    reasons=[]
    if len(set(r['participant'] for r in rows))<10:reasons.append('fewer than 10 participant clusters')
    for name in ['model','action']:
        m=result[name]
        if m['accuracy']<.95:reasons.append(name+' accuracy below 95%')
        if not m['participant_bootstrap95'] or m['participant_bootstrap95'][0]<.95:
            reasons.append(name+' lower interval insufficient')
        if any(not r['n'] for r in m['classes'].values()):reasons.append(name+' missing class')
    if task=='pesan':
        if result['model']['macro']['f1']<.85:reasons.append('macro F1 below proposal target')
        if result['model']['classes'][d.U]['recall']<.90:reasons.append('urgent recall below proposal target')
        if result['urgent_held']:reasons.append('audit held urgent messages')
    if task=='halaman' and result['productive_blocked']:reasons.append('audit blocked productive pages')
    if task!='scroll' and {r['mode'] for r in rows}!=set(d.MODES):reasons.append('missing modes')
    if task=='scroll':reasons.append('trace replay cannot validate device capture')
    return reasons


def run(task,candidate=False):
    path=ROOT/(task+'.csv')
    with path.open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    check(rows,task)
    # Participant overlap with other tasks in the same cohort is allowed.
    if not (ROOT/'development_ids.txt').exists():
        raise ValueError('Siapkan daftar ID pengembangan sebelum mengevaluasi kohort baru')
    if (ROOT/'development_ids.txt').exists():
        ids=set((ROOT/'development_ids.txt').read_text().splitlines())
        if any(r['participant'] in ids or r['group'] in ids for r in rows):
            raise ValueError('Partisipan atau grup pernah digunakan untuk pengembangan')
    dest=ROOT/(task+'.result.json')
    if dest.exists(): raise FileExistsError('Kohort sudah dinilai. Jangan gunakan untuk tuning.')
    if task=='scroll': result=scroll_eval(rows)
    else:
        bundle=d.deployed(task,d.candidate_specs() if candidate else None)
        result=text_eval(task,bundle,rows)
        result['by_mode']={}
        for mode in d.MODES:
            indexes=[i for i,r in enumerate(rows) if r['mode']==mode]
            if indexes:
                result['by_mode'][mode]=dict(n=len(indexes),**{
                    k:float(np.mean([result[k]['_hits'][i] for i in indexes])) for k in ('model','action')})
        result['error_lines']=[i+2 for i in range(len(rows)) if
            not result['model']['_hits'][i] or not result['action']['_hits'][i]]
    for name in ['model','action']:
        part=result[name]
        part['participant_bootstrap95']=clustered_interval(rows,part.pop('_hits'))
        part.pop('iid_interval95',None)
    sizes=Counter(r['participant'] for r in rows)
    result.update(participants=len(sizes),max_rows_per_person=max(sizes.values()),
        groups=len(set(r['group'] for r in rows)),
        dataset_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [*Path('.').glob('*.py'),Path('public_weights.json'),Path('context_weights.json')]},
        variant='candidate' if candidate else 'baseline',
        blockers=review(task,result,rows))
    result['status']='BLOCKED' if result['blockers'] else 'MANUAL_REVIEW_REQUIRED'
    with dest.open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(dest,result['model']['accuracy'],result['action']['accuracy'])


if __name__=='__main__':
    if sys.argv[1:] == ['init']: init()
    elif len(sys.argv)==3 and sys.argv[1] in ('pesan','halaman') and sys.argv[2]=='--candidate':run(sys.argv[1],True)
    elif len(sys.argv)==2 and sys.argv[1] in SCHEMA: run(sys.argv[1])
    else: raise SystemExit('python field.py init | pesan | halaman | scroll')
