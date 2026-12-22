"""Behavioral parity on known regression inputs, not a human accuracy estimate."""
import json,unittest,subprocess,shutil
from pathlib import Path
import deepfocus as d
from challenge import CASES,ROUTING,PAGES

@unittest.skipUnless(shutil.which('node'),'needs Node 20+')
class ExtensionTest(unittest.TestCase):
    def test_models(self):
        rows=[]
        for task in d.LABELS:
            m=d.deployed(task)
            for t,h in ([(t,'') for a in (CASES,ROUTING) for b in a.values() for t in b] if task=='pesan' else [(t,h) for _,t,h in PAGES]):
                y,p=d.predict(m,t,h)
                rows.append([task,t,d.host(h),y,p])
        subprocess.run(['node','-e',"""
const fs=require('fs'),vm=require('vm')
for(const f of ['bundle','model'])vm.runInThisContext(fs.readFileSync('extension/'+f+'.js','utf8'))
;(async()=>{for(const [k,t,h,y,p] of JSON.parse(fs.readFileSync(0,'utf8'))){
 const a=await classify(k,t,h)
 if(a.label!==y||Math.abs(a.score-p)>1e-6)throw Error('Mismatch '+t)
}})()
"""],input=json.dumps(rows),check=True,text=True)
    def test_browser_logic(self):
        subprocess.run(['node','test_browser.mjs'],check=True)
    def test_permissions(self):
        m=json.loads(Path('extension/manifest.json').read_text())
        self.assertEqual(set(m['permissions']),{'storage','scripting','alarms'})
        self.assertNotIn('host_permissions',m)
        self.assertEqual(m['optional_host_permissions'],['https://*/*'])
