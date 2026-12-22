"""Package baseline parameters for Chromium, without Python, network access or participant data."""
from pathlib import Path
import json
from deepfocus import BASE,STOP,LABELS
from public_model import ENGLISH
from signals import GROUPS
root=Path(__file__).resolve().parent
data=dict(specs=json.loads((root/'public_weights.json').read_text()),groups=GROUPS,base=BASE,
          stop=sorted(STOP),labels=LABELS,en=sorted(ENGLISH))
(root/'extension'/'bundle.js').write_text('const DF='+json.dumps(data,separators=(',',':'))+';\n')
