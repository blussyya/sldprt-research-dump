from pathlib import Path
from hashlib import sha256
import json,sys

S=Path(sys.argv[1])
p=S/'EXP2192/check.py';t=p.read_text()
exec(compile(t[:t.index('exec(compile(Path(__file__)')],str(p),'exec'),globals())
p=S/'EXP2192/curve_bound.inc'
exec(compile(p.read_text().replace('elif k==12:', 'elif k==7:'),str(p),'exec'),globals())
p=S/'EXP2268/check.py';t=p.read_text()
exec(compile(t[t.index('NULL='):t.index('for e in json.load(sys.stdin):')],str(p),'exec'),globals())
P=json.loads(Path(sys.argv[2]).read_bytes())
First=next(x for x in P if x['peer']['typedSPTrim'] and x['peer']['degree']==1 and not x['peer']['periodic'] and not x['peer']['rational'])
rows=json.load(sys.stdin)
(s,x),=[(r,a) for r in rows for a in r['candidates'] if a.get('pairInput')]
p=x['pairInput'];q=x['input']
assert (s['h'],s['expanded'],x['edge'],x['fin'],x['peer'],s['surface'])==(
    First['h'],First['digest'],First['edge'],First['fin'],First['peer']['fin'],First['surface'])
assert x['peerInfo']==First['peer']
O,N,X=map(F,p['plane'])
Y=cross(N,X)
J=tuple(x-inner(N,X)/inner(N,N)*n for x,n in zip(X,N))
assert inner(N,N)>0 and inner(J,J)>0 and inner(Y,Y)>0
R=dict(h=s['h'],code=s['code'],frame=s['expanded'],edge=x['edge'],
       finPair=[x['peer'],x['fin']],surfacePair=[First['peer']['surface'],s['surface']],
       planeRawPerpendicular=inner(N,X)==0,planeOrthonormal=inner(N,N)==inner(X,X)==1 and inner(N,X)==0)
a,up=curve(p['uv'])
b,us=curve(q['uv'])
bp=[F(w)[0] for w in p['par']]
bs=[F(w)[0] for w in q['par']]
R['parameterDirections']=[cmp(bp[1],bp[0]),cmp(bs[1],bs[0])]
assert x['primary'] is None
assert a[0]==b[0]==1 and not any(g['periodic'] or g['rational'] for g in (p['uv'],q['uv']))
def one_piece(L,t):
    d,n,K,D,_=L
    low,high=sorted(t)
    return D[0]<=low<high<=D[1] and not any(low<k<high for k in K)
if not one_piece(a,bp) or not one_piece(b,bs):
    R['status']='literal UV interval not one occupied canonical span'
    print(json.dumps(R,sort_keys=True,separators=(',',':')))
    sys.exit()
g=q['grid']
assert shape(g)==('declaredKnotLayout',None)
axes=[logical_axis(A) for A in g['axis']]
assert [axis for axis,(_,meta) in zip('uv',axes) if meta['tailIndices']]==s['padded']
assert all(v is not None for v,_ in axes)
error,G=shape(dict(g,axis=[v for v,_ in axes]))
assert error is None and G is not None
us0=[us(t) for t in bs]
assert all(u is not None for u in us0)
R['peerWholeUvWithinCanonicalOriginalExtended']=all(max(K[d],D[0],T[0])<=v<=min(K[n],D[1],T[1])
               for u in us0 for v,(d,n,K,D,T) in zip(u,G[0]))
assert R['peerWholeUvWithinCanonicalOriginalExtended']
for i,(d,n,K,_,_) in enumerate(G[0]):
    l,h=sorted([u[i] for u in us0])
    assert all(K.count(k)<=d for k in set(K) if l<=k<=h and l<h and K[d]<k<K[n])
edge=F(p['edgeWord'])[0]
W=list(map(lambda v:F(v)[0],p['vertexWords']))
assert edge>0 and all(w>0 for w in W)
# B_SURFACE FIN order is peer then own; PLANE FIN order is the reverse.
V=list(map(F,q['fin']))
T=[list(map(F,z)) for z in (p['points'],q['trim'])]
R['savedWordOrder']=[str(w) for w in W]
def test(points,v,w):
    return [cmp(d2(a,b),z**2) for a,b,z in zip(points,v,w)]
R['trimVsOwnVertex']=[test(T[0],V[::-1],W[::-1]),test(T[1],V,W)]
R['trimVsWrongVertex']=[test(T[0],V,W),test(T[1],V[::-1],W[::-1])]
if not all(x==-1 for z in R['trimVsOwnVertex'] for x in z) or not all(x==1 for z in R['trimVsWrongVertex'] for x in z):
    R['status']='literal saved endpoint order not disambiguated by own VERTEX words'
    print(json.dumps(R,sort_keys=True,separators=(',',':')))
    sys.exit()
assert R['parameterDirections'][0]==R['parameterDirections'][1]
P0=[tuple(o+u*x+v*y for o,x,y in zip(O,X,Y)) for u,v in [up(t) for t in bp]]
Q0=[eval_grid(G,*u) for u in us0]
assert all(x==eval_grid(G,*u,alternate=True)==direct(G,*u) for x,u in zip(Q0,us0))
R['bSurfaceTraceAtKnownEndpointHasExactPriorSavedXYZ']=all(a==b for a,b in zip(Q0,T[1]))
assert R['bSurfaceTraceAtKnownEndpointHasExactPriorSavedXYZ']
R['evaluatedRawPlaneVsAssignedVertex']=test(P0,V[::-1],W[::-1])
R['evaluatedNormalizedPlaneUpperVsAssignedVertex']=[
    cmp(normalized_gap(*up(t),O,J,Y,v)[1],w**2) for t,v,w in zip(bp,V[::-1],W[::-1])]
R['evaluatedSurfaceVsAssignedVertex']=test(Q0,V,W)
R['orderedRawEndpointExact']=[a==b for a,b in zip(P0,Q0[::-1])]
R['wrongOrderRawEndpointVsEdge']=[cmp(d2(a,b),edge**2) for a,b in zip(P0,Q0)]
R['edgeWord']=str(edge)
R['bound']=whole_affine_pair(a,b,G,sorted(bp),sorted(bs),up,us,O,N,X,Y,J,edge)
R['status']='whole guarded pair bounds'
print(json.dumps(R,sort_keys=True,separators=(',',':')))
