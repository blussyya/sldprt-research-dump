from collections import Counter, defaultdict
from fractions import Fraction as Q

import json
import lzma
import struct
import sys


def words(x):
    b = bytes.fromhex(x['word'])
    assert len(b) == x['end']-x['at']
    return tuple(Q(i[0]) for i in struct.iter_unpack('>d',b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def sign(x):
    return (x>0)-(x<0)


p = json.load(lzma.open(sys.argv[1]))
a = json.load(open(sys.argv[2]))
raw = json.load(sys.stdin)
assert len(raw) == len(p['frames']) == 14
meta = {(f['h'],f['stream'],f['frame']):f for f in p['frames']}
geom = {}
for f in raw:
    k = (f['h'],f['stream'],f['frame'])
    other = meta[k]
    assert (f['streamDigest'],f['expandedDigest']) == (other['streamDigest'],other['expandedDigest'])
    for r in f['C']:
        geom[k+(r['index'],)] = (r,{q['index']:q for q in f['data']})
m = {(f['h'],f['stream'],f['frame'],r['curve']):(f,r) for f in p['frames'] for r in f['records']}
groups = defaultdict(dict)
for h,s,j,c,sur,d,slot,i,kind,sense,turn,at,_,sd,ed in a['rows']:
    k = (h,s,j,c)
    f,r = m[k]
    q,table = geom[k]
    z = table[d]
    assert (sd,ed) == (f['streamDigest'],f['expandedDigest'])
    assert z['type']==4 and z['refs']==[['INTERSECTION',c,'intersection_data']]
    assert q['chart']['index']==r['chart'] and q['chart']['parsedXYZMatches']
    assert 0<=i<r['sampleCount'] and [sur,kind] == r['surfaceOrder'][slot]
    assert d==r['data'] and at==r['dataRange'][0]+(4*i+2*slot)*8
    assert i not in groups[k+(slot,)] and sense==1
    groups[k+(slot,)][i]=turn
assert len(groups)==97
count = Counter()
result = []
for k,g in sorted(groups.items()):
    f,r = m[k[:4]]
    q,table = geom[k[:4]]
    slot = k[-1]
    n = r['sampleCount']
    full = set(range(n))
    if set(g)!=full:
        count['incomplete angular slot']+=1
        continue
    count['all angular samples']+=1
    zset = {x[0] for x in r['exactUnambiguousProjectionWords'] if x[2:4]==['axial',slot]}
    if zset!=full:
        count['incomplete axial slot after angular pass']+=1
        continue
    count['all angle and axial samples']+=1
    assert n==2
    pts = words(q['chart']['position'])
    pts = [pts[i:i+3] for i in range(0,len(pts),3)]
    limits = q['limits']
    assert all(l['type']=='L' and words(l['position'])==pts[i] and
               next(w for w in r['limitWitnesses'] if w[0]==i)==[i,l['index'],'L',0,[i]]
               for i,l in enumerate(limits))
    assert r['positionRowsWithWitness']==list(range(n))
    s = q['surfaces'][slot]
    v = s['values']
    O,A,X = [tuple(map(Q,v[key])) for key in ('pvec','axis','x_axis')]
    Y = cross(A,X)
    assert dot(A,A)==dot(X,X)==dot(Y,Y)==1 and dot(A,X)==0
    d = [tuple(x-y for x,y in zip(P,O,strict=True)) for P in pts]
    uv = [(dot(P,X),dot(P,Y)) for P in d]
    axial = [dot(P,A) for P in d]
    vals = words(table[r['data']]['values'])
    ang = [vals[4*i+2*slot] for i in range(n)]
    assert axial==[vals[4*i+2*slot+1] for i in range(n)]
    det = uv[0][0]*uv[1][1]-uv[0][1]*uv[1][0]
    radius = Q(v['radius'])
    slopes = [Q(0)] if s['kind']=='CYLINDER' else [Q(v['sin_half_angle'])/Q(v['cos_half_angle']),-Q(v['sin_half_angle'])/Q(v['cos_half_angle'])]
    match = [[radius+t*z>0 and x*x+y*y == (radius+t*z)**2 for ((x,y),z) in zip(uv,axial,strict=True)] for t in slopes]
    direction = sign(ang[1]-ang[0])
    count['angular order '+str(direction)]+=1
    count['nonzero angular determinant']+=bool(det)
    count['same two sample shifts']+=g[0]==g[1]
    count['literal support slot has both endpoints (any slope)']+=any(all(x) for x in match)
    count['literal support slot has both endpoints (all slopes)']+=all(all(x) for x in match)
    result.append({'key':k,'frameDigest':f['expandedDigest'],'kind':s['kind'],'limitIDs':[l['index'] for l in limits],
                   'storedAngleOrder':direction,'determinantSign':sign(det),
                   'transverseDotSign':sign(dot(*uv)), 'axialOrder':sign(axial[1]-axial[0]),
                   'roundedSampleTurns':[g[0],g[1]],'literalEndpointTestsBySlope':match,
                   'intersectionSense':q['sense'],'peerKind':q['surfaces'][1-slot]['kind']})
print(json.dumps({'counts':count,'distinctCurves':len({tuple(r['key'][:4]) for r in result}),
                  'rows':result},sort_keys=True,separators=(',',':')))
