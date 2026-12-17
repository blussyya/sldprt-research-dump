from collections import Counter, defaultdict
import json
from pathlib import Path
import struct
import sys

P = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(P/f'EXP{x}') for x in (183, 192)]
from arrays import arrays, inputs
from virtual import recover

def read(p):
    return json.load(open(p))

frames = defaultdict(set)
for d, i, c, name, a, z, *_rest, poses in read(sys.argv[4])['rows']:
    if len(poses) == 1:
        frames[d[:8], i, a, z].add(tuple([poses[0][0], *poses[0][2], *poses[0][4]]))
reviews = defaultdict(dict)
for r in read(sys.argv[3])['edges']:
    reviews[r[0], r[1]][r[4]-2] = r
old = {(d,c,at):end for d,c,at,end,kind in read(sys.argv[5])['edgeEnds']
       if kind=='sgExtEnt_c'}
controls = [read(path) for path in sys.argv[6:]]
assert all(not control['edges'] for control in controls)
assert all([r[:14] for r in control['vertices']] ==
           [r[:14] for r in read(sys.argv[3])['vertices']] for control in controls)
C, results = Counter(), []
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    sha, c = f['sha'], f['version']
    d = sha[:8]
    if (d, c) not in reviews:
        continue
    for s in f['streams']:
        if s['type'] != 'Config-N-ResolvedFeatures':
            continue
        b, i = s['data'], s['id']
        try:
            A = list(arrays(b,c))
            additional, _ = recover(b,c,A)
            A.extend(r[0] for r in additional)
        except (AssertionError, IndexError, ValueError, struct.error):
            continue
        for a, z, points, lines, arcs, _ in A:
            for ix, line in enumerate(lines):
                at = line[1] + 43
                r = reviews[d,c].get(at)
                if not r:
                    continue
                k = (d, c, at)
                C['independentLineBoundary'] += 1
                assert line[4] == r[9]
                assert not any(r[9]+v == line[4] for v in (-2, 2))
                C['oldEdgeReturnWrong'] += k in old and line[4] != old[k]
                u,v = struct.unpack_from('<HH',b,line[3])
                assert max(u,v)<len(points)
                if (d,i,a,z) not in frames:
                    C['noCheckedPlane'] += 1
                    continue
                planeSet=frames[d,i,a,z]
                assert len(planeSet)==1
                plane,*frame=next(iter(planeSet))
                o,R=frame[:3],frame[3:]
                def xy(k):
                    x,y=struct.unpack_from('<dd',b,points[k][3]+2)
                    return tuple(o[j] + R[3*j]*x + R[3*j+1]*y for j in range(3))
                C['withCheckedPlane'] += 1
                C['sameFeatureAndStamp'] += len({tuple(x[2:4]) for x in r[13]})==1
                results.append([sha,i,c,s['name'],a,z,at,ix,r[9],u,v,plane,r[12],r[13],r[14],
                                [xy(u),xy(v)], o, R])
print(json.dumps(dict(counts=C, rows=sorted(results)),indent=2,sort_keys=True))
