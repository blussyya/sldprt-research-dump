from fractions import Fraction as Q
from itertools import pairwise,product
from math import nextafter,inf,isfinite
from struct import unpack
import sys,json,lzma

def W(r,nullable=False):
    z=unpack('>'+('d'*((r[1]-r[0])//8)),bytes.fromhex(r[2]))
    return tuple(None if nullable and i==-3.14158e13 else Q(i) for i in z)
def cell(x):
    f=float(x)
    assert isfinite(f) and Q(f)==x
    return ((Q(nextafter(f,-inf))+x)/2,(x+Q(nextafter(f,inf)))/2)
def basis(K,p,k,x):
    a=[Q(i==k) for i in range(len(K)-1)]
    for d in range(1,p+1):
        a=[((x-K[i])*a[i]/(K[i+d]-K[i]) if K[i+d]>K[i] else 0)+
           ((K[i+d+1]-x)*a[i+1]/(K[i+d+1]-K[i+1]) if K[i+d+1]>K[i+1] else 0) for i in range(len(a)-1)]
    assert sum(a)==1 and all(z>=0 for z in a)
    return a
def span(K,p,n,x):
    assert K[p]<=x<=K[n]
    return next(k for k in range(p,n) if K[k]<=x<K[k+1] or K[k]<x==K[k+1]==K[n])
def point(K,p,pts,x):
    w=basis(K,p,span(K,p,len(pts),x),x)
    h=[sum(a*b for a,b in zip(w,q)) for q in zip(*pts)]
    assert h[-1]>0
    return tuple(v/h[-1] for v in h[:-1])
def shape(K,M,n,p,nk):
    a=W(K,True)
    if not 2<=nk<=len(a)==len(M) or any(x not in (0,None) for x in a[nk:]) or any(M[nk:]):return None
    if any(x is None for x in a[:nk]) or any(x>=y for x,y in pairwise(a[:nk])) or any(not 0<j<=p+1 for j in M[:nk]):return None
    k=[x for x,j in zip(a[:nk],M[:nk]) for _ in range(j)]
    return k if len(k)==n+p+1 and k[p]<k[n] else None
def pi2():
    def at(x):
        q=sum((-1)**j*x**(2*j+1)/(2*j+1) for j in range(64))
        return q,q+x**129/129
    a,b=at(Q(1,5));c,d=at(Q(1,239))
    return 2*(16*a-4*d),2*(16*b-4*c)
TWOPI=pi2()
def exp(x):
    assert x>0
    k=x.numerator.bit_length()-x.denominator.bit_length()
    return k-(x<Q(2)**k)
def rel(a,b):
    if a[1]<b[0]:return 'below'
    if b[1]<a[0]:return 'above'
    if a[0]<b[0] and b[1]<a[1]:return 'strictly contains'
    return 'unresolved overlap'
def diff(A,B):return B[0]-A[1],B[1]-A[0]
def intersect(A,B):return max(A[0],B[0]),min(A[1],B[1])
def class_uv(x):
    p,d,n,nk=x['shape'];periodic,closed,rat=x['flags']
    C,K,M=x['arr']
    k=shape(K,M,n,p,nk)
    q=W(C); ends=[W(r)[0] for r in x['ends']]
    result={'degree':p,'flags':x['flags'],'periodicUnwrappedDiagnosticOnly':periodic,
            'trimOrderSign':(ends[1]>ends[0])-(ends[1]<ends[0])}
    if k is None or d!=2+rat or len(q)!=d*n:
        return None,None,{**result,'refusal':'unsupported UV array'}
    dom=(k[p],k[n]); result['endsEqualLiteralKnotBounds']=[u==v for u,v in zip(ends,dom)]
    result['trimParamsOrderedBothInDomain']=min(ends)<max(ends) and all(dom[0]<=u<=dom[1] for u in ends)
    if not result['trimParamsOrderedBothInDomain']:
        return None,None,{**result,'refusal':'saved trim outside literal UV domain'}
    pts=[q[i:i+d]+(() if rat else (Q(1),)) for i in range(0,len(q),d)]
    if not all(a[-1]>0 for a in pts):return None,None,{**result,'refusal':'nonpositive UV weight'}
    uv=[point(k,p,pts,t) for t in ends]
    result['uvEndsExactEqual']=[a==b for a,b in zip(*uv)]
    if x['host'] and isinstance(x['host'],list) and p==1 and n==2 and not rat and not periodic and ends==list(dom):
        assert uv==[q[:2],q[2:4]]
        result['linearUVIdentityAtCanonicalKnots']=True
        if uv[0][1]==uv[1][1] and uv[0][0]<uv[1][0]:
            delta=uv[1][0]-uv[0][0]
            result['literalAngularWidthVsTurn']=rel((delta,delta),TWOPI)
            result['literalTurnDeficitBand']=[exp(TWOPI[0]-delta),exp(TWOPI[1]-delta)+1]
            pa,pb=map(cell,ends);ua,ub=[cell(v[0]) for v in uv]
            result['parameterToAngularControlsExactIdentity']=ends==[v[0] for v in uv]
            result['rawTrimParameterCellDifferenceVsTurn']=rel(diff(pa,pb),TWOPI) if result['parameterToAngularControlsExactIdentity'] else None
            result['rawAngularControlCellDifferenceVsTurn']=rel(diff(ua,ub),TWOPI)
            result['holdFirstRawAngularControlThenTargetVsSecondCell']=rel(ub,(uv[0][0]+TWOPI[0],uv[0][0]+TWOPI[1]))
            # Fixed source UV curve: permit only latent trim params which
            # are in the literal canonical domain. Its affine range is exact.
            admissible=[intersect(T,dom) for T in (pa,pb)]
            reach=[tuple(point(k,p,pts,t)[0] for t in z) for z in admissible]
            result['fixedLiteralUVWithInDomainTrimCellsVsTurn']=rel(diff(*reach),TWOPI)
    return uv,dom,result
def bs_endpoints(x,uv,xyz,cylinder=None):
    if uv is None:return {'refusal':'UV endpoints unavailable'}
    C=W(x['c']);dim=x['dim'];a=x['axes']
    assert dim==3+x['rational']
    K=[shape(v['K'],v['M'],v['n'],v['p'],v['nk']) for v in a]
    if any(v is None for v in K):return {'refusal':'unsupported surface knot arrays'}
    bounds=[(k[v['p']],k[v['n']]) for k,v in zip(K,a)]
    original=[W(v['original']) for v in a]; extended=[W(v['extended']) for v in a]
    inside=[[lo<=q<=hi for (lo,hi),q in zip(bounds,u)] for u in uv]
    admitted=[[all(z[0]<=q<=z[1] for z in (bounds[j],original[j],extended[j])) for j,q in enumerate(u)] for u in uv]
    pts=[C[i:i+dim]+(() if x['rational'] else (Q(1),)) for i in range(0,len(C),dim)]
    nu,nv=[v['n'] for v in a]; assert len(pts)==nu*nv and all(g[-1]>0 for g in pts)
    def at(t):
        if not all(q[0]<=x<=q[1] for q,x in zip(bounds,t)):return None
        B=[basis(k,v['p'],span(k,v['p'],v['n'],x),x) for k,v,x in zip(K,a,t)]
        hh=[sum(B[0][i]*B[1][j]*pts[i*nv+j][m] for i in range(nu) for j in range(nv)) for m in range(4)]
        assert hh[-1]>0
        return tuple(h/hh[-1] for h in hh[:-1])
    y=list(map(at,uv))
    z=[sum((a-b)**2 for a,b in zip(i,j)) if i is not None else None for i,j in zip(y,xyz)]
    sep=sum((a-b)**2 for a,b in zip(*y)) if all(t is not None for t in y) else None
    cert=None
    if cylinder:
        O,A,X,R=map(W,cylinder);r,=R
        assert sum(a*a for a in A)==sum(a*a for a in X)==1 and sum(a*b for a,b in zip(A,X))==0
        cert=[]
        assert uv[0][0]==uv[1][0] and sorted(y[1] for y in uv)==list(bounds[1])
        for j in (1,2,3,4):
            T=Q(j,5)
            uvp=tuple((1-T)*a+T*b for a,b in zip(*uv));P=at(uvp)
            assert P is not None
            D=tuple(p-o for p,o in zip(P,O))
            q=sum(a*a for a in D)-sum(a*b for a,b in zip(D,A))**2
            residual=q-r*r
            assert q>=0 and residual<0
            # Inside the cylinder, r <= r+sqrt(q) < 2r.
            distance=[exp(-residual/(2*r)),exp(-residual/r)+1]
            cert.append([j,-1,exp(-residual),distance])
    return {'pairedCylinderInteriorSquaredRadialResidual':cert, 'surfacePeriodicClosed':[[v['periodic'],v['closed']] for v in a],
            'uvEndsAtCanonicalEndpoints':[[q==lo or q==hi for (lo,hi),q in zip(bounds,u)] for u in uv],
            'inLiteralKnotDomain':inside,'inAllLiteralIntervals':admitted,
            'savedTrimEndpointsExactlyOnEvaluatedCoordinates':[None if q is None else not q for q in z],
            'equalEvaluatedEnds':None if sep is None else not sep,
            'evaluatedEndJoinGapExponent':None if not sep else exp(sep)//2}
prior={r['h']:r for r in json.load(lzma.open(sys.argv[1])) if r['h'][:8] in ('0314b484','7920fd2d')}
rows=[]
for r in json.load(sys.stdin):
    h=r['h']
    for e,b,_,trims in r['edges']:
        pair=[];cylinder=None
        for t in trims:
            x=t.pop()
            assert x is not None
            uv,dom,p=class_uv(x)
            xyz=[W(w) for w in x['xyz']]
            if h.startswith('0314b484') and e==11 and t[6]=='CYLINDER':
                cylinder=x['host']
            support=bs_endpoints(x['host'],uv,xyz,cylinder) if t[6]=='B_SURFACE' else None
            pair.append({'fin':t[0],'peer':t[1],'trim':t[2],'sp':t[3],'surface':t[5],'supportKind':t[6],
                         'loop':x['loop'],'chain':x['chain'],'senses':x['senses'],'spOriginal':x['spOriginal'],
                         'spToleranceWord':x['spToleranceWord'],'uv':p,'splineSupportEndpoints':support,
                         'savedXYZEndsBitEqual':x['xyz'][0][2]==x['xyz'][1][2],'savedXYZEndsExactEqual':xyz[0]==xyz[1]})
        assert all(len(t['chain'])>=1 and any(z[0]==t['fin'] for z in t['chain']) for t in pair)
        rows.append([h,r['code'],r['expandedDigest'],e,b,pair])
    assert r==prior.pop(h)
assert not prior and len(rows)==5
print(json.dumps(rows,separators=(',',':')))
