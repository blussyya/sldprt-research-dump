from collections import defaultdict
from pathlib import Path
import json
import lzma
import subprocess
import sys

s,t,d=map(Path,sys.argv[1:])
def read(p):
    return json.loads(p.read_bytes())
p=s/'EXP2166'
roster={r['h']:r for r in json.loads(subprocess.check_output([sys.executable,'-B',str(p/'scope.py'),str(s)]))}
candidates=defaultdict(lambda:defaultdict(list))
for m in json.loads(lzma.decompress((p/'proof.json.xz').read_bytes()))['sources']:
    for q in m['results']:
        if q['arc']!='halfTurn' or sorted(u['type'] for u in q['uses'])!=['CYLINDER','PLANE']:continue
        u,=[u for u in q['uses'] if u['type']=='CYLINDER']
        assert u['status']=='exactCompleteRing'
        candidates[m['h']][u['face']].append([q['edge'],u['surface'],m['frame']])
rows=[roster[h]|dict(wanted=sorted(v),candidate=v) for h,v in sorted(candidates.items())]
assert len(rows)==37 and sum(len(r['wanted']) for r in rows)==88
(t/'roster.json').write_text(json.dumps(rows,sort_keys=True))
src=(p/'read.cjs').read_text()
f=(s/'EXP2213/faces.inc').read_text()
m="      assert(f?.name==='FACE'&&bodyOf(f)===B&&surface?.name==='PLANE');"
assert f.count(m)==1
f=f.replace(m,(d/'guard.inc').read_text())
j='faceSense:physicalSense(f),loops:[],'
assert f.count(j)==1
f=f.replace(j,'faceSense:physicalSense(f),surfaceSense:physicalSense(surface),candidates:scope.candidate[id],loops:[],')
mark='    result.rims=[];'
assert src.count(mark)==1
(t/'read.cjs').write_text(src.replace(mark,f+'\n'+mark))
