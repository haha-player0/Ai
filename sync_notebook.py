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
cells[0]['source'][1]='**Belum tervalidasi di lapangan.** Demo memakai 180 contoh per tugas serta 18 pesan dan 36 halaman tambahan khusus pelatihan. Semua angka pada notebook adalah simulasi. Target rilis ≥95% per fungsi dan per keputusan akhir. Tabel di bawah mencatat sasaran proposal kelompok.\n'
cells[0]['source'][0]='# DeepFocus · Penjaga Fokus Berbasis AI untuk Mengurangi Fragmentasi Perhatian Mahasiswa\n'
env={}
for cell in cells:
    if cell['cell_type']!='code':continue
    out=io.StringIO()
    with contextlib.redirect_stdout(out):exec(''.join(cell['source']),env)
    cell['execution_count']=None
    cell['outputs']=[dict(output_type='stream',name='stdout',text=out.getvalue().splitlines(True))] if out.getvalue() else []
    print(cell['id'],out.getvalue()[-90:])
p.write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf8')
