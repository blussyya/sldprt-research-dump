"""Prove the unchanged finite curves in two embedded wire frames."""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys

proof=Path(sys.argv[1])
w=[[int(x[0]),x[1],x[2],x[3]] for r in json.loads(proof.read_text()) if r['h'].startswith('06b5063b')
   for s in r['streams'] if s['name'].endswith('Config-0-ResolvedFeatures') for x in s['sections']]
expected=[s['sha'] for r in json.loads(proof.read_text()) if r['h'].startswith('06b5063b')
          for s in r['streams'] if s['name'].endswith('Config-0-ResolvedFeatures')]
assert len(w)==2 and len(expected)==1


def vector(values):
    return tuple(map(F,values))


def dyadic_bounds(d):
    if d==0:return None
    k=d.numerator.bit_length()-d.denominator.bit_length()
    while F(2)**k>d:k-=1
    while F(2)**(k+1)<=d:k+=1
    assert F(2)**k<=d<F(2)**(k+1)
    return [k,k+1]


accepted=[]
controls=[]
for r in map(json.loads,sys.stdin):
    nodes={p:(t,x) for p,t,x in r['nodes']}

    def get(i,t):
        k,p=nodes[i]
        assert k==t
        return p

    def one(t):
        i,=[i for i,(n,_) in nodes.items() if n==t]
        return i,get(i,t)

    body_at,b=one('BODY')
    sh=get(b['shell'],'SHELL')
    region=get(b['region'],'REGION')
    assert b['body_type']==2 and region['type']=='V' and sh['body']==region['body']==body_at
    assert region['shell']==b['shell'] and sh['region']==b['region']
    assert not sh['face'] and not sh['front_face'] and not sh['next'] and not region['next']
    i,e=one('EDGE')
    assert sh['edge']==i and e['owner']==b['shell'] and e['previous']==e['next']==0
    fin=get(e['fin'],'FIN')
    reverse=get(fin['other'],'FIN')
    assert reverse['other']==e['fin'] and fin['edge']==reverse['edge']==i
    assert (fin['sense'],reverse['sense'])==('+','-')
    for f in (fin,reverse):
        assert not any(f[k] for k in ('loop','forward','backward','curve','next_at_vx'))
    start,end=(get(f['vertex'],'VERTEX') for f in (reverse,fin))
    assert b['vertex']==fin['vertex'] and end['next']==reverse['vertex']
    assert start['previous']==fin['vertex'] and not end['previous'] and not start['next']
    assert start['owner']==end['owner']==body_at
    assert start['fin']==fin['other'] and end['fin']==e['fin']
    P,Q=(get(v['point'],'POINT') for v in (start,end))
    assert P['owner']==reverse['vertex'] and Q['owner']==fin['vertex']
    assert not P['next'] and not Q['previous'] and P['previous']==end['point'] and Q['next']==start['point']
    assert b['boundary_point']==end['point'] and b['boundary_curve']==e['curve']
    B=get(e['curve'],'B_CURVE')
    assert B['owner']==i and B['sense']=='+' and not B['geometric_owner']
    n=get(B['nurbs'],'NURBS_CURVE')
    assert (n['degree'],n['n_vertices'],n['vertex_dim'],n['n_knots'])==(5,6,3,2)
    assert not any(n[k] for k in ('periodic','closed','rational'))
    K=get(n['knots'],'KNOT_SET')['knots']
    M=get(n['knot_mult'],'KNOT_MULT')['mult']
    assert K==[0,1] and M==[6,6]
    V=get(n['bspline_vertices'],'BSPLINE_VERTICES')['vertices']
    raw=r['exactWords']
    data=raw[str(n['bspline_vertices'])]
    point_words=[raw[str(g['point'])] for g in (start,end)]
    assert [struct.unpack('<d',bytes.fromhex(x))[0] for x in data]==V
    assert all(bytes.fromhex(x)==struct.pack('<d',v) for x,v in zip(raw[str(n['knots'])],K))
    signed_zero_count=sum(x=='0000000000000080' for x in data)
    point_signs=[x==y for x,y in zip(point_words,(data[:3],data[-3:]))]
    assert point_signs==[True,True]
    T=[vector(V[j:j+3]) for j in range(0,len(V),3)]
    assert len(T)==6 and all(p[2]==0 for p in T)
    a,z=vector(P['pvec']),vector(Q['pvec'])
    assert a==T[0] and z==T[-1] and a!=z
    x=[p[0] for p in T]
    derivatives=[5*(v-u) for u,v in zip(x,x[1:])]
    m=(x[-1]>x[0])-(x[-1]<x[0])
    assert m and all(v*m>=0 for v in derivatives) and any(v*m>0 for v in derivatives)
    assert r['rf']==expected[0]
    assert r['p'] in [x[0] for x in w] and len(r['unresolved'])==2
    assert any(x['from']==body_at and x['field']=='next' for x in r['unresolved'])
    assert not any(x['from'] in {i,e['fin'],fin['other'],fin['vertex'],reverse['vertex'],e['curve'],B['nurbs']} for x in r['unresolved'])
    hash_controls=sha256(bytes.fromhex(''.join(data))).hexdigest()
    controls.append(T)
    accepted.append(dict(file=r['h'],rf=r['rf'],section=[r['p'],r['end']],inner=r['inner'],
                         body=body_at,shell=b['shell'],edge=i,fin=[e['fin'],fin['other']],
                         points=[start['point'],end['point']],degree=5,knotDomain=K,mult=M,controlsDigest=hash_controls,
                         exactEndpoint=[a==T[0],z==T[-1]],swappedEndpoint=[z==T[0],a==T[-1]],
                         xDerivativeSigns=[(v>0)-(v<0) for v in derivatives],unusedLinks=r['unresolved'],
                         planarZExactlyZero=True, endpointWordEquality=point_signs, negativeZeroControlCount=signed_zero_count))
assert len(accepted)==2
u,v=controls
mirror_differences=[abs(a-b) for (x,y,z),(xx,yy,zz) in zip(u,v) for a,b in [(-x,xx),(y,yy),(z,zz)]]
assert max(mirror_differences)>0
print(json.dumps(dict(frames=accepted,largestReflectedControlWordDifferenceMetresPow2=dyadic_bounds(max(mirror_differences)),
                      reflectedControlComponentsIdentical=sum(x==0 for x in mirror_differences)),
                 sort_keys=True,separators=(',',':')))
