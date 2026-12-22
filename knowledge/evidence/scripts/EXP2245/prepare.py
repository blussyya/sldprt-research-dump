from collections import defaultdict
from pathlib import Path
import json
import subprocess
import sys

s,t,d,proof=map(Path,sys.argv[1:])
p=s/'EXP2166'
roster={r['h']:r for r in json.loads(subprocess.check_output([sys.executable,'-B',str(p/'scope.py'),str(s)]))}
chosen=defaultdict(list)
for j in json.loads(proof.read_bytes())['sources']:
    if j['reason']=='finiteOrientedHalfCylinder':
        chosen[j['h']].append([j['face'],j['loop'],j['frame'],j['loopEdges'][1],j['loopEdges'][3]])
assert len(chosen)==23 and sum(len(j) for j in chosen.values())==61
rows=[roster[h]|dict(cylinders=y) for h,y in sorted(chosen.items())]
(t/'roster.json').write_text(json.dumps(rows,sort_keys=True))
src=(p/'read.cjs').read_text(); f=(s/'EXP2213/faces.inc').read_text()
mark='    result.planar=[];'
assert f.count(mark)==1
f=f.replace(mark,(d/'neighbors.inc').read_text()+'\n'+mark)
mark="      assert(f?.name==='FACE'&&bodyOf(f)===B&&surface?.name==='PLANE');"
assert f.count(mark)==1
f=f.replace(mark,(d/'face-guard.inc').read_text())
mark='faceSense:physicalSense(f),loops:[],'
assert f.count(mark)==1
f=f.replace(mark,'faceSense:physicalSense(f),surfaceSense:physicalSense(surface),via:neighbors.get(id),loops:[],')
mark='    result.rims=[];'
assert src.count(mark)==1
(t/'read.cjs').write_text(src.replace(mark,f+'\n'+mark))
