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
header=''.join(cells[11]['source']).split('"""Session scoring')[0]
footer='platform,aktivitas_aktif='+''.join(cells[11]['source']).split('platform,aktivitas_aktif=',1)[1]
cells[11]['source']=(header+code('scrolling')+'\n'+code('activity').replace('def decide(', 'def decide_activity(')+'\n'+footer).splitlines(True)
cells[7]['source']=[s.replace('prioritas,panggilan))','prioritas,panggilan,pesan))') for s in cells[7]['source']]
cells[0]['source'][1]='**Belum tervalidasi di lapangan.** Demo memakai 180 contoh per tugas serta 18 pesan dan 36 halaman tambahan khusus pelatihan. Semua angka pada notebook adalah simulasi. Target rilis ≥95% per fungsi dan per keputusan akhir. Tabel di bawah mencatat sasaran proposal lama.\n'
env={}
for cell in cells:
    if cell['cell_type']!='code':continue
    out=io.StringIO()
    with contextlib.redirect_stdout(out):exec(''.join(cell['source']),env)
    cell['execution_count']=None
    cell['outputs']=[dict(output_type='stream',name='stdout',text=out.getvalue().splitlines(True))] if out.getvalue() else []
    print(cell['id'],out.getvalue()[-90:])
p.write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf8')
