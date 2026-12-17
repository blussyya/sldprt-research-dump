from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import struct
import sys

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P/f'EXP{x}') for x in (183, 192)]
from arrays import arrays, inputs
from virtual import recover

T = 1e-9  # radians
C, checked = defaultdict(Counter), []
by_file=defaultdict(list)
for r in json.load(open(sys.argv[3])):
    by_file[r[0],r[1]].append(r)
read=lambda p:json.load(open(p))
replay=[x for x in read(sys.argv[4])['edgeEnds'] if x[0]=='checkedAngle']
wanted={(x[1],x[2],x[5]):x for x in replay}
groups=defaultdict(list)
for x in replay:
    assert x[8]==1 and all(t[1]=='sgLineHandle' for t in x[10])
    groups[x[1],x[2],x[3],x[4]].append(x)
for rr in groups.values():
    pair=sorted(rr,key=lambda x:x[5])
    assert len(pair)==2 and pair[0][6]==pair[1][5] and [x[7] for x in pair]==[2,3]
    assert struct.pack('<d',pair[0][9])==struct.pack('<d',pair[1][9]) and pair[0][10]==pair[1][10]
    C['paired']['exactMode2Mode3Copies']+=1
assert all(not any(x[0]=='checkedAngle' for x in read(p)['edgeEnds']) for p in sys.argv[5:])
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    for s in f['streams']:
        i,b=s['id'],s['data']
        if (d,i) not in by_file:
            continue
        try:
            A=list(arrays(b,c))
            additional,_=recover(b,c,A)
            A.extend(x[0] for x in additional)
        except (AssertionError, IndexError, struct.error):
            continue
        A={r[0]:r for r in A}
        for x in by_file[d,i]:
            _,_,_,a,obj,body,value,*other,style,mode,flag,refs=x
            active=(d,c,obj) in wanted
            if not active:
                continue
            if a not in A:
                continue
            _,_,points,lines,*_=A[a]
            slots=[v[3] for v in refs]
            if max(slots)>=len(lines) or min(slots)<0:
                C['actual']['unmatchedLineSlot']+=1
                checked.append([d,i,c,a,obj,slots,len(lines),None])
                continue
            vectors=[]
            for slot in slots:
                ent=lines[slot]
                u,v=struct.unpack_from('<HH',b,ent[3])
                aa,bb=[struct.unpack_from('<2d',b,points[j][3]+2) for j in (u,v)]
                vectors.append([y-x for x,y in zip(aa,bb)])
            (ax,ay),(bx,by)=vectors
            if math.hypot(ax,ay)*math.hypot(bx,by)==0:
                continue
            scalar=struct.unpack_from('<d',b,value)[0]
            phi=math.atan2(ax*by-ay*bx,ax*bx+ay*by)
            results=[abs(scalar-z)<=T for z in (phi,abs(phi),math.pi-abs(phi),2*math.pi-abs(phi))]
            C['actual']['geometryTested']+=1
            for label,v in zip(('signed','positive','supplement','complement'),results):
                C['actual'][label]+=v
            if mode==2 and results[2]:
                C['actual']['literalFitsSupplement']+=1
            checked.append([d,i,c,a,obj,slots,len(lines),results,
                            abs(scalar-(math.pi-abs(phi)))])
print(json.dumps(dict(counts=C,checked=sorted(checked)),indent=2,sort_keys=True))
