"""EXP-820. Read the selected code-9000 sphere axis from its owning sketch."""
import json
import math
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP815'))
from read_revolved_controls import (LR, R, arrays, body_width, candidates,
                                   features_tag, generic, inputs, planes, pose,
                                   u16, u32, unit, xml)

sha = '55877f0df36b5bd8d2951d16d3263e65a12b7eac2094bb8374131783242b7805'
root, maps = map(Path, sys.argv[1:3])
F, = (f for f in inputs(root, maps) if f['sha'] == sha)
c = F['version']
assert c == 9000
S, = (s for s in F['streams'] if s['type'] == 'Config-N-ResolvedFeatures' and R in s['data'])
b = S['data']
ft = features_tag(b)
kw, = (q for q in F['streams'] if q['type'] in ('KeyWords', 'KeyWords__ZLB'))
names = {(int(x.get('id')), x.get('Name')): x.tag
         for x in xml(kw) if x.get('id') and x.get('Name')}
rows = [(p, j, names[j, n]) for p, _, j, n in candidates(b, ft) if (j, n) in names]
a = b.index(R) + len(R)
owner, = (j for p, j, k in rows if p == a and k == 'Feature')
s, child, k = max(q for q in rows if q[0] < a)
assert k == 'Sketch'
G, = (x for x in arrays(b, c) if s < x[0] < x[1] < a)
P = planes(next(x for x in F['streams'] if x['name'] == S['name'].rsplit('-', 1)[0] + '-LWDATA'), c)
poses = []
for m in re.finditer(b'\x02\x00\x00\x00', b[G[1]:a]):
    j = G[1] + m.start()
    try:
        v = pose(b, j, c)
    except (AssertionError, IndexError, struct.error):
        continue
    if v[1] in P and v[5:7] == P[v[1]][2:]:
        poses.append((j, v[1]))
(q, plane), = poses
O, _, M, _ = P[plane]

def world(j):
    x, y = struct.unpack_from('<2d', b, G[2][j][3] + 2)
    return tuple(O[i] + M[3*i]*x + M[3*i+1]*y for i in range(3))

t = b.index(LR, a) + len(LR)
j = t + 4 + body_width(c)
assert u32(b, t + 4) == 2 and u32(b, j) == child and b[j+12:j+16] == b'\xff'*4
L = {u32(b, o[1]): struct.unpack_from('<HH', b, o[3]) for o in G[3]}
A = {u32(b, o[1]): (u16(b, o[2]), *struct.unpack_from('<HH', b, o[3])) for o in G[4]}
h = j + 20
p = u32(b, h)
assert p in L and u32(b,h-4) not in L and u32(b,h+4) in A
d, = (v[2] + 4 for v in generic(b, ft, c) if v[0] > t and v[-2:] == ('D1', 'D'))
sweep = struct.unpack_from('<d', b, d)[0]
assert abs(sweep-2*math.pi) <= 1e-12
print(json.dumps(dict(file=sha, save=c, stream=S['id'], owner=owner, sketch=child,
                      axisWrapper=t, axisOwnerOffset=j, axisLineP=[h,p],
                      adjacentU32=[u32(b,h-4),u32(b,h+4)],
                      sketchPointSlots=L[p], pose=q, plane=plane, axis=unit(*map(world,L[p])),
                      sweep=[d,sweep]), sort_keys=True))
