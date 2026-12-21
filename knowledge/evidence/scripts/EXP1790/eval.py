"""Evaluate the unchanged two-dimensional p-curves on their own spline supports."""
from collections import Counter
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
import json
import sys

source=Path(sys.argv[1])/'EXP1745/check.py'
s=source.read_text()
candidate={}
exec(compile(s[:s.index('def rounded')],str(source),'exec'),candidate)
bits,num,shape,evaluate,direct=[candidate[k] for k in ('bits','num','make_shape','evaluate','direct_homogeneous')]
boor,cox=[candidate[k] for k in ('boor_coeff','independent_basis')]
def numbers(q): return tuple(map(num,bits(q))) if q is not None else None
def axis_for(s):
    ks=numbers(s['knots']);p=s['d'];n=s['n'];m=s['mult']
    assert p==1 and n>=2 and s['dim']==2 and not s['rational'] and not s['periodic']
    assert ks and len(m)==len(ks) and all(a<b for a,b in zip(ks,ks[1:])) and all(1<=x<=2 for x in m)
    k=tuple(x for x,a in zip(ks,m) for _ in range(a))
    assert len(k)==n+p+1 and k[p]<k[n]
    return (p,n,k,(k[p],k[n]),(k[p],k[n]))
def band(d2):
    if d2==0:return None
    p=(d2.numerator.bit_length()-d2.denominator.bit_length())//2
    def bound(k): return Q(2)**(2*k)
    while bound(p)>d2:p-=1
    while bound(p+1)<=d2:p+=1
    return p
def eq(p,q):
    return p==q if p is not None and q is not None else None
def compare_gap(p,q):
    return band(sum((a-b)**2 for a,b in zip(p,q))) if p is not None and q is not None else None
def interval(x,y,b0,b1):
    return b0<=min(x,y)<=max(x,y)<=b1
rows=json.load(sys.stdin); prior=json.load(open(sys.argv[2])); out=[]; C=Counter()
for a,b in zip(rows,prior,strict=True):
    for e in a['finsWithAlternative']:
        context=e[-1]; src=context.pop('geometrySource')
        if not src: continue
        i=dict(file=a['h'],body=a['body'],edge=e[0],fin=e[1],trim=e[2],pcurve=src['curve'],surf=src['surf'])
        err,S=shape(src['grid'])
        if err:
            C[err]+=1;out.append({**i,'refused':err});continue
        T=axis_for(src['uv']); raw=numbers(src['uv']['c'])
        assert raw and len(raw)==2*T[1]
        P=list(zip(raw[::2],raw[1::2],strict=True)); X=[numbers(p)[0] for p in src['par']]
        if not (T[2][1]<=min(X)<max(X)<=T[2][T[1]]):
            C['trimOutsidePcurveDomain']+=1;out.append({**i,'refused':'trimOutsidePcurveDomain'});continue
        ts=sorted({*X,*[t for t in T[2] if min(X)<t<max(X)]})
        def uv(t):
            u=boor(T,t);v=cox(T,t);assert u==v and u is not None
            p,w=u
            return tuple(sum(P[j][axis]*a for j,a in enumerate(w,p)) for axis in range(2))
        U=list(map(uv,ts)); cover=True
        pcurveJoinOpen=all(T[2].count(k)<=T[0] for k in ts[1:-1])
        supportJoinOpen=True
        subranges=[]
        for a0,b0 in zip(U,U[1:]):
            points={Q(0),Q(1)}
            for axis,(d,n,k,orig,ext) in enumerate(S[0]):
                cmap=Counter(k); lo,hi=sorted((a0[axis],b0[axis]))
                for x in cmap:
                    if lo<x<hi:
                        if cmap[x]>d:supportJoinOpen=False
                        points.add((x-a0[axis])/(b0[axis]-a0[axis]))
                if lo!=hi and any(k[d]<x<k[n] and cmap[x]>d for x in (lo,hi)):
                    supportJoinOpen=False
            subranges.append(len(points)-1)
        for a0,b0 in zip(U,U[1:]):
            for j,(d,n,k,orig,ext) in enumerate(S[0]):
                cover&=interval(a0[j],b0[j],max(k[d],orig[0],ext[0]),min(k[n],orig[1],ext[1]))
        B=list(map(uv,X))
        Y=[evaluate(S,*t) for t in B]
        assert Y==[evaluate(S,*t,alternate=True) for t in B]
        assert Y==[direct(S,*t) if y is not None else None for t,y in zip(B,Y)]
        continuous=cover and pcurveJoinOpen and supportJoinOpen
        C['continuouslyRepresented']+=continuous
        Z=[evaluate(S,*reversed(t)) for t in B]
        J=list(map(numbers,src['trim'])); F=list(map(numbers,src['fin']))
        te=[eq(p,q) for p,q in zip(Y,J)]; fe=[eq(p,q) for p,q in zip(Y,F)]
        sg=[eq(p,q) for p,q in zip(Z,F)]
        dis=[compare_gap(p,q) for p,q in zip(Y,F)]
        swaps=[eq(p,q) for p,q in zip(Y,F[::-1])]
        C['admitted']+=1
        C['domainRepresented']+=cover
        C['exactTrimEndpoints']+=te.count(True);C['exactFinEndpoints']+=fe.count(True)
        C['exactFinBoth']+=all(x is True for x in fe)
        C['exactCheckedOwnSurfaceTrim']+=continuous and all(x is True for x in te+fe) and not all(x is True for x in sg)
        C['reverseExactFinEndpoints']+=swaps.count(True);C['swappedUvExactFinEndpoints']+=sg.count(True)
        out.append({**i,'literalSupportDomainThroughout':cover,'linearUvPieces':len(ts)-1,'nativeSplineCellPieces':sum(subranges),'continuousAdmittedComposition':continuous,
            'trimXYZExact':te,'ownedFinXYZExact':fe,'reverseOwnedFinXYZExact':swaps,
            'swappedUvFinXYZExact':sg,'nonzeroFinDistancePowerOfTwoMetres':dis,
            'guards':[y is not None for y in Y]})
    assert a==b
assert len(out)==24
print(json.dumps(dict(counts=dict(C),rows=out),separators=(',',':'),sort_keys=True))

