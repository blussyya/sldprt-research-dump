"""EXP-821. Read directed sketch paths before the raised-stop extrusion."""
import gzip
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B/'EXP811'))
from read_raised_extrusion import R, T, area, arrays, clip, group, inputs, tag

ROOT, MAPS, EARLIER = map(Path, sys.argv[1:4])
prior = json.loads(EARLIER.read_text())
part = next(f for f in inputs(ROOT, MAPS) if f['sha'] == prior['part'])
stream = next(s for s in part['streams'] if s['id'] == 10)
c, b = part['version'], stream['data']
assert c == 18000 and stream['type'] == 'Config-N-ResolvedFeatures'
L0, Z0 = 213773, 219823
lead = struct.unpack_from('<4H3IH', b, L0)
assert lead[:4] == (0x87c1, 0x281, 0x824b, 0x24e)
_, _, _, _, sketch, second, idx, count = lead
assert idx == 0 and count == 251
p = L0 + 22
end = p + 24*count
assert end == Z0-4 and b[end:Z0] == bytes(4) and b.startswith(tag('moICE_c'),Z0)
assert all(p + d + 24*count != Z0-4 for d in (-2,2))
seq = []
freq = defaultdict(list)
for j in range(count):
    q = p+24*j
    t, a, v, u, k, w, i, tail = struct.unpack_from('<4H4I', b, q)
    assert t in (0x87c7,0x87cb) and (a,v,u,k,w,tail) == (*lead[1:6],0)
    seq.append((i,t))
    freq[i].append(t)
assert sum(len(v) == 2 and set(v) == {0x87c7,0x87cb} for v in freq.values()) == 121
assert len(freq) == 130
ref = json.loads(gzip.decompress((B/'EXP292/ranges.json.gz').read_bytes()))
seen = [q for q in ref if q[0] == part['sha'] and q[1] == stream['id'] and q[-2] == sketch]
assert len(seen) == 736 and {struct.unpack_from('<I', b, q[6]+4)[0] for q in seen} == {second}
G = next(x for x in arrays(b,c) if x[0] == 47913)
xy = [struct.unpack_from('<2d', b, q[3]+2) for q in G[2]]
lines = [(*struct.unpack_from('<II', b,q[1]),struct.unpack_from('<HH', b,q[3])) for q in G[3]]
_,_,reuse,_ = group(b,b.index(R)-4,c)
_,regs,_,_ = group(b,113479,c,reuse)
assert len(regs) == 29
plate = json.loads((B/'EXP811/checked-raised-extrusion.json').read_text())
capY = plate['capLevels'][1]
M = struct.unpack_from('<9d',b,plate['facePlane'][2])
O = struct.unpack_from('<3d',b,plate['facePlane'][0])
baseR = struct.unpack_from('<9d', b, prior['plane'][2])
base = []
for _,k,values,_ in prior['caseRows']:
    if k != 'line':
        continue
    for off in values:
        x,y = struct.unpack_from('<2d',b,off)
        base.append((baseR[0]*x+baseR[1]*y, baseR[6]*x+baseR[7]*y))
bounds = [(i, f(v[i] for v in base), sign)
          for i in (0,1) for f,sign in ((min,1),(max,-1))]
counts = defaultdict(Counter)
hits, geometry, used = [], [], set()

def ordered(Z, g, swap=False):
    e = [tuple(xy[k] for k in g[i]) for i,_ in Z]
    e = [v[::-1] if (t==0x87c7) != swap else v for v,(_,t) in zip(e,Z)]
    return e, max(math.dist(a[1], q[0]) for a,q in zip(e,e[1:]+e[:1]))

for i, r in enumerate(regs):
    slots = [d[-1] for d in r[3]]
    for scope in ('P','secondary','slot'):
        g = {(l if scope == 'slot' else lines[l][scope == 'secondary']):lines[l][2] for l in slots}
        for j in range(len(seq)-len(g)+1):
            Z = seq[j:j+len(g)]
            if len(g) != len(slots) or {k for k,t in Z} != g.keys():
                continue
            Y, err = ordered(Z,g)
            _, wrong = ordered(Z,g,True)
            counts[scope].update(dict(windows=1,closed=err<=T,swapped=wrong<=T))
            if scope != 'P' or err > T:
                continue
            assert wrong > T and not used.intersection(range(j,j+len(g)))
            used.update(range(j,j+len(g)))
            Q = [e[0] for e in Y]
            hits.append([i,j,len(g),err,wrong,area(Q)])
            Q = [(O[0]+M[0]*x+M[1]*y,O[2]+M[6]*x+M[7]*y) for x,y in Q]
            for k,bound,sign in bounds:
                Q = clip(Q,k,bound,sign)
            assert len(Q) >= 3 and abs(area(Q)) > T*T
            geometry.append([i,j,[[x,capY,z] for x,z in Q]])

assert counts['P'] == {'windows':37,'closed':37,'swapped':0}
assert counts['secondary'] == {'windows':13,'closed':0,'swapped':0}
assert counts['slot'] == {'windows':30,'closed':0,'swapped':28}
assert len(used) == 148 and len({q[0] for q in hits}) == 19
fields = [[L0,L0+8,'headerClassWordsUnknown'],[L0+8,L0+12,'sketchId'],
          [L0+12,L0+16,'nsriWordMirror'],[L0+16,L0+20,'headerWordUnknown'],
          [L0+20,p,'rowCount']]
for j,(_,t) in enumerate(seq):
    q = p+24*j
    fields.extend([[q,q+2,'reverseTag' if t==0x87c7 else 'forwardTag'] if j in used else [q,q+2,'rowTagUnknown'],
                   [q+2,q+8,'rowClassWordsUnknown'],[q+8,q+12,'sketchId'],
                   [q+12,q+16,'nsriWordMirror'],
                   [q+16,q+20,'segmentP' if j in used else 'rowKeyUnknown'],
                   [q+20,q+24,'rowTailUnknown']])
fields.append([end,Z0,'tableTailUnknown'])
report = dict(part=part['sha'],stream=stream['id'],save=c,sketch=sketch,count=count,
              range=[L0,Z0],keyPairs=121,unpaired=9,directedRows=len(used),
              counts=counts,hits=hits,fields=fields)
if sys.argv[4] == '-':
    print(json.dumps(dict(part=part['sha'],stream=stream['id'],geometry=geometry)))
else:
    Path(sys.argv[4]).write_text(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n')
