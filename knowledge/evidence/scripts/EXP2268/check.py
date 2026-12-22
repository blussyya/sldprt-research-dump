from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'),globals())
NULL=bytes.fromhex('c2bc928f996e0000')
counts=Counter(); R=[]
def logical_axis(a):
    raw=bits(a['knots']); m=a['mults']; k=a['nKnots']; n=a['nVerts']; d=a['degree']
    if (a['periodic'] or not 0<d<n or len(raw)!=len(m) or k>len(raw) or
       any(num(w) is None for w in raw[:k]) or any(not 0<x<=d+1 for x in m[:k]) or
       any(w!=NULL or x for w,x in zip(raw[k:],m[k:])) or sum(m[:k])!=n+d+1):
        return None,None
    p=a['knots'][0]
    f=dict(a,mults=m[:k],knots=[p,p+8*k,b''.join(raw[:k]).hex()])
    return f,dict(degree=d,controls=n,declaredDistinct=k,physicalPairs=len(raw),
       tailIndices=list(range(k,len(raw))),tailMultiplicity=m[k:],expanded=sum(m[:k]))
def perturb(a,case):
    raw=bits(a['knots']); m=a['mults']; k=a['nKnots']; p=a['knots'][0]
    if not len(raw)>k:return a
    if case=='shiftedKnots':
        raw=raw[1:]+raw[:1]
    elif case=='shiftedMultiplicities':
        m=m[1:]+m[:1]
    elif case=='wrongDistinctCount':
        k+=1
    else:raise AssertionError(case)
    return dict(a,nKnots=k,knots=[p,p+8*len(raw),b''.join(raw).hex()],mults=m)

for e in json.load(sys.stdin):
    q,=[x for x in e['sides'] if x['kind']!='PLANE']
    if q['kind']!='B_SURFACE':continue
    x=q['peerInput']; g=x['grid']
    h=e['hash']; error,G0=shape(g)
    sides=[logical_axis(z) for z in g['axis']]
    assert all(a is not None for a,_ in sides)
    gd=dict(g,axis=[a for a,_ in sides])
    fail,G=shape(gd)
    assert fail is None and G is not None
    padded=any(t['tailIndices'] for _,t in sides)
    assert (error=='declaredKnotLayout')==padded
    assert not padded or not any(logical_axis(perturb(a,z))[0] for (a,w) in zip(g['axis'],sides)
        if w[1]['tailIndices'] for z in ('shiftedKnots','shiftedMultiplicities','wrongDistinctCount'))
    u,uv=curve(x['uv'])
    T=[F(z)[0] for z in x['par']]; L=sorted(T);assert L[0]<L[1] and u[0]==1
    assert not x['uv']['periodic'] and not x['uv']['rational']
    assert u[3][0]<=L[0] and L[1]<=u[3][1]
    knots=sorted(set([*L,*[s for s in u[2] if L[0]<s<L[1]]]))
    assert len(knots)==2
    us=[uv(v) for v in knots];assert all(v is not None for v in us)
    domain=[(max(K[d],O[0],E[0]),min(K[n],O[1],E[1])) for d,n,K,O,E in G[0]]
    R0=dict(h=h,edge=e['edge'],fin=q['fin'],surface=q['surface'],frame=e['frame'],
        rawEvaluatorRefusal=error,axes=[z for _,z in sides],finiteDegreeOneUVStaysInDomain=all(
           lo<=v<=hi for row in us for v,(lo,hi) in zip(row,domain)))
    R.append(R0)
    counts['paddedTrimSources' if padded else 'unpaddedControls']+=1
    if not R0['finiteDegreeOneUVStaysInDomain']:
        counts['finiteDomainWithheld']+=1;continue
    E=[eval_grid(G,*uv(t)) for t in T]
    assert all(y==eval_grid(G,*uv(t),alternate=True)==direct(G,*uv(t)) for t,y in zip(T,E))
    A=[F(y) for y in x['trim']];V=[F(y) for y in x['fin']]
    assert all(not any(a is None for a in Q0) for Q0 in A+V)
    trace=[a==b for a,b in zip(E,A)]
    R0.update(peerEvaluatedEndsEqualSavedXYZ=trace,
        peerEndsBelowOwnVertexWords=[d2(y,v)<word(w)**2 for y,v,w in zip(E,V,q['vertexWords'])],
        alternateControlOrderEqualSavedXYZ=[eval_grid(G,*uv(t),layout='alternate')==b for t,b in zip(T,A)])
    if not padded:
        assert G0==G and all(trace)
    else:
        counts['paddedEndpointsEqualXYZ']+=sum(trace)
        counts['paddedEndpointsBelowVertexWords']+=sum(R0['peerEndsBelowOwnVertexWords'])
        counts['paddedTransposeXYZHits']+=sum(R0['alternateControlOrderEqualSavedXYZ'])
assert counts==dict(paddedTrimSources=9,unpaddedControls=6,paddedEndpointsEqualXYZ=6,
    paddedEndpointsBelowVertexWords=18,paddedTransposeXYZHits=3)
assert all(r['finiteDegreeOneUVStaysInDomain'] for r in R)
assert len({p['surface'] for p in R if p['rawEvaluatorRefusal']})==6
print(json.dumps(dict(counts=counts,sources=R),sort_keys=True,separators=(',',':')))
