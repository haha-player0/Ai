"""Embed the same local decision logic in the existing standalone Colab notebook."""
import json
from pathlib import Path
import io
import contextlib

p=Path('Attention_Fragmentation.ipynb')
nb=json.loads(p.read_text(encoding='utf8'))
cells=nb['cells']
cells[11]['id']='scroll-11'
def code(name):
    return Path(name+'.py').read_text(encoding='utf8')
cells[1]['source']=(code('signals')+'\n'+code('edge')+'\n'+
                    'import json'+code('deepfocus').split('import json',1)[1]).splitlines(True)
cells[10]['source']=['## 6. Perpindahan video pendek\n','Pilih fitur dan jumlah perpindahan manual sejak membuka feed. Video awal dan autoplay tidak dihitung. Peringatan keempat dan pembatasan mulai perpindahan keenam. Notebook menyimulasikan keputusan tanpa mengunci aplikasi eksternal.']
ns={}
exec(code('activity'),ns)
choices=[p+' | '+f for p,items in ns['CATALOG'].items() for f in items]
header='#@title Uji fitur aktif\nkegiatan = "Instagram | Reels" #@param '+json.dumps(choices)+'\nperpindahan = 4 #@param {type:"slider",min:0,max:30,step:1}\n'
footer='''
platform,fitur=kegiatan.split(' | ',1)
hasil=replay(platform,fitur,'m'*perpindahan)
print(hasil['action'], '·',hasil['count'],'perpindahan · pembatasan',hasil['remaining'],'detik')
'''
cells[11]['source']=(header+code('activity')+'\n'+footer).splitlines(True)
cells[7]['source']=[s.replace('prioritas,panggilan))','prioritas,panggilan,pesan))') for s in cells[7]['source']]
cells[0]['source'][0]='# DeepFocus · Penjaga Fokus Berbasis AI untuk Mengurangi Fragmentasi Perhatian Mahasiswa\n'
cells[0]['source'][1]='Eksperimen dengan data publik dan contoh sintetis. Skor berasal dari forum dan halaman berlabel sementara. Belum teruji di perangkat mahasiswa.\n'
cells[1]['source']=(code('context_features')+'\n'+code('public_model').replace('from context_features import augment,route_hint','')+'\n'+''.join(cells[1]['source'])).splitlines(True)
cells[0]['source']=[s.replace('Ai#readme','Ai/tree/deepfocus-context#readme').replace('dan waktu.','dan petunjuk semantik.').replace('sama dengan deepfocus.py','menggabungkan modul model dan kebijakan') for s in cells[0]['source']]
cells[2]['source']=['## 2. Muat bobot beku\n','Training dilakukan di luar notebook dengan train_public.py. Model pesan memakai dua jalur bahasa. Model halaman menggabungkan judul dan domain dengan petunjuk tujuan.']
spec=Path('public_weights.json').read_text()
import hashlib
test=json.loads(Path('public_test.json').read_text())
assert test['weights_sha256']==hashlib.sha256(spec.encode()).hexdigest()
cells[3]['source']=(['#@title Muat parameter model publik\n','specs=json.loads(\n']+
    [repr(spec[i:i+160])+'\n' for i in range(0,len(spec),160)]+
    [")\n","message_model=deployed('pesan',specs)\n","page_model=deployed('halaman',specs)\n"])
cells[4]['source']=['## 3. Hasil uji tersimpan\n','Data forum berbahasa Inggris memakai konversi skor urgensi. Label halaman berasal dari pencarian dan tinjauan awal. Ini ringkasan pengujian sebelumnya, tanpa menjalankan ulang data mentah.']
summary={t:[test[t]['model']['n'],test[t]['model']['accuracy'],test[t]['model']['macro']['f1'],test[t]['action']['accuracy']] for t in ('pesan','halaman')}
cells[5]['source']=['summary='+repr(summary)+'\n',"for task,(n,acc,f1,action) in summary.items():print(task,n,'akurasi',format(acc,'.2%'),'macro-F1',format(f1,'.2%'),'keputusan',format(action,'.2%'))\n"]
cells[6]['source']=['## 4. Coba keputusan DeepFocus\n','Skor adalah dukungan model statistik untuk label. Pengaman dapat mengubah keputusan. Gunakan contoh fiktif.']
cells[7]['source']=[line.replace('panggilan,pesan))','panggilan,pesan,message_model))') for line in cells[7]['source']]
cells[8]['source']=[line.replace('domain = "instagram.com"','domain = "instagram.com/reels"') for line in cells[8]['source']]
cells[2]['source']=['## 2. Pilih simulasi\n','Model awal dimuat secara default. Kandidat memakai penanda permintaan, batas kirim khusus bahasa Inggris dan potongan rute halaman. Hasil uji di bawah memakai sumber publik yang sama untuk kedua model.']
overlay=Path('context_weights.json').read_text()
cells[3]['source']=['#@title Pilih model\n','candidate = False #@param {type:"boolean"}\n']+cells[3]['source'][1:-3]+[')\n','if candidate:specs.update(json.loads(\n']+[repr(overlay[i:i+160])+'\n' for i in range(0,len(overlay),160)]+['))\n']+cells[3]['source'][-2:]
comparison=json.loads(Path('transfer_test.json').read_text())
summary={variant:{t:[comparison[t][variant]['model']['n'],comparison[t][variant]['model']['accuracy'],comparison[t][variant]['model']['macro']['f1'],comparison[t][variant]['action']['accuracy']] for t in ('pesan','halaman')} for variant in ['previous','candidate']}
cells[5]['source']=['summary='+repr(summary)+'\n',"for version,table in summary.items():\n"," for task,(n,acc,f1,action) in table.items(): print(version,task,n,'akurasi',format(acc,'.2%'),'macro-F1',format(f1,'.2%'),'keputusan',format(action,'.2%'))\n"]
env={}
for cell in cells:
    if cell['cell_type']!='code':continue
    out=io.StringIO()
    with contextlib.redirect_stdout(out):exec(''.join(cell['source']),env)
    cell['execution_count']=None
    cell['outputs']=[dict(output_type='stream',name='stdout',text=out.getvalue().splitlines(True))] if out.getvalue() else []
    print(cell['id'],out.getvalue()[-90:])
p.write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf8')
