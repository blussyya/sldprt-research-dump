"""Read the paired placement records before the code-7000 flat box."""
from collections import defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

def frame(b,a):
    flag=b[a]
    if flag!=1:
        return None
    R=struct.unpack_from('<13d',b,a+1)
    if not all(math.isfinite(v) for v in R) or R[-1]!=1:
        return None
    x,y,z=(R[i:i+3] for i in (0,3,6))
    def dot(a,b): return sum(a*b for a,b in zip(a,b))
    if any(abs(dot(u,u)-1)>1e-12 for u in (x,y,z)):
        return None
    if any(abs(dot(u,v))>1e-12 for u,v in ((x,y),(x,z),(y,z))):
        return None
    return R

root,maps,flat,native=map(Path,sys.argv[1:])
wanted=defaultdict(list)
for q in json.loads(flat.read_text()):
    if q['save']==7000:
        wanted[q['file']].append(q)
N={(q['file'],q['stream']):q for q in json.loads(native.read_text())}
R=[]
for f in inputs(root,maps):
    for q in wanted.pop(f['sha'],()):
        n=N[f['sha'],q['stream']]
        b=f['streams'][q['stream']]['data']
        for r in q['rows']:
            stop=r['boxAt']
            a,z=stop-301,stop-134
            A,B=frame(b,a),frame(b,z)
            assert A is not None and B is not None
            assert b[a:a+105]==b[z:z+105]
            wrong={h:bool(frame(b,a+h) and frame(b,z+h)) for h in (-2,-1,1,2)}
            owning=[k for k in n['labels'] if (k['atom'],k['owner'])==(r['atom'],r['modifier'])]
            assert len(owning)==1 and len(owning[0]['matches'])==1
            R.append(dict(file=f['sha'],stream=q['stream'],code=f['version'],boxAt=stop,boxSketch=r['boxSketch'],
                          start=a,alternate=z,atom=r['atom'],owner=r['modifier'],match=owning[0]['matches'][0],
                          matrix=A[:9],translation=A[9:12],scale=A[12],shiftControls=wrong))
assert not wanted
print(json.dumps(sorted(R,key=lambda r:(r['file'],r['stream'],r['start'])),indent=1))
