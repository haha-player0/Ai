"""Regression only. Compare native Java decisions to the JS reference on the same SMS."""
import csv
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
JAR = Path(os.environ['ORG_JSON_JAR']).resolve()
if not JAR.is_file():
    raise FileNotFoundError('Expected org.json 20240303 JAR')
with (ROOT / 'private/messages_1500.csv').open(encoding='utf-8') as f:
    texts = [' '.join(row['text'].split()) for row in csv.DictReader(f)]
assert len(texts) == 1500
rows = '\n'.join(texts) + '\n'
script = """
const fs=require('fs'),vm=require('vm')
for(const f of ['bundle','model'])vm.runInThisContext(fs.readFileSync('extension/'+f+'.js','utf8'))
;(async()=>{
 for(const t of fs.readFileSync(0,'utf8').trimEnd().split('\\n')){
  const a=await classify('pesan',t)
  console.log(a.i===2&&a.score<.80?1:a.i)
 }
})()
"""
old = subprocess.check_output(['node', '-e', script], input=rows, text=True, cwd=ROOT).splitlines()
with tempfile.TemporaryDirectory() as folder:
    test = ROOT / 'android/tests'
    subprocess.run(['java', 'com.sun.tools.javac.Main', '-cp', str(JAR), '-d', folder,
                    *sorted(test.glob('*.java')), ROOT / 'android/src/Urgency.java'], check=True)
    new = subprocess.check_output(['java', '-cp', folder + os.pathsep + str(JAR), 'id.deepfocus.mobile.Compare'],
                                  cwd=ROOT / 'android/out/app/assets', input=rows, text=True).splitlines()
pairs = [line.split() for line in new]
assert len(pairs) == len(old) == len(texts)
print('Agreement before protection', sum(x == y[0] for x,y in zip(old,pairs)))
print('Agreement after protection', sum(x == y[1] for x,y in zip(old,pairs)))
assert all(x == y[0] or y[1]=='0' for x,y in zip(old,pairs))
