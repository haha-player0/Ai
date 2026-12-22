import json,unittest
import deepfocus as df
from pilot import FILE,plan,render
from pilot_results import rows,CONFIG,KEYS

class PilotTest(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual(FILE.read_text(),render({t:df.deployed(t) for t in df.LABELS}))
        for n in range(10,21):
            for k in (0,1):
                self.assertLessEqual(abs(sum(p[k] for p in plan()[:n])*2-n),1)
    def test_export(self):
        data=dict(id='P01',model=CONFIG['model'],protocol=CONFIG['version'],consent=True,records=[])
        for period in range(2):
            on,lesson=[x^period for x in plan()[0]]
            events=[dict(action=s['action'] if on else ('Izinkan' if s['domain'] else 'Kirim'),at=s['at'],received=s['at'],hidden=False,ack=None,opens=0,attempts=0) for s in CONFIG['scenes'][lesson]]
            data['records'].append(dict(enabled=on,lesson=lesson,elapsed=1200,events=events,answers=KEYS[lesson],quiz=8,hidden=0,switches=0,reloads=0,digest=0,distraction=2,sus=[4]*10 if on else []))
        self.assertEqual(rows(data)[0]['urgent_seconds'],580)
        with self.assertRaises(ValueError):rows(dict(data,consent=False))
        with self.assertRaises(ValueError):rows(dict(data,id='DEMO'))
        data['records'][0]['quiz']=4
        with self.assertRaises(ValueError):rows(data)
