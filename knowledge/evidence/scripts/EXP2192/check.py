from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from math import isqrt
from pathlib import Path
import json
import struct
import sys

S=Path(sys.argv[1])
p=S/'EXP1745/check.py';g={};t=p.read_text();exec(compile(t[:t.index('def rounded')],str(p),'exec'),g)
bits,num,boor,cox,shape,eval_grid,direct=[g[k] for k in ('bits','num','boor_coeff','independent_basis','make_shape','evaluate','direct_homogeneous')]


def F(v):return tuple(map(num,bits(v)))
def inner(a,b):return sum(x*y for x,y in zip(a,b))
def diff(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def cmp(a,b=0):return (a>b)-(a<b)
def d2(a,b):return inner(diff(a,b),diff(a,b))
def word(v):
    assert v[0]=='positive'
    return Q(struct.unpack('>d',bytes.fromhex(v[2]))[0])
def floorbin(q):
    assert q>0
    n=(q.numerator.bit_length()-q.denominator.bit_length())//2
    while q<Q(2)**(2*n):n-=1
    while q>=Q(2)**(2*(n+1)):n+=1
    return n

def curve(s):
    kd,kd0=F(s['knots']),s['mult'];d,n,dim=s['d'],s['n'],s['dim']
    C=F(s['c']); rational=s['rational']
    assert len(kd)==len(kd0) and 0<d<n and len(C)==n*dim and dim==2+int(rational)
    assert all(m>0 and m<=d+1 for m in kd0) and all(a<b for a,b in zip(kd,kd[1:]))
    K=tuple(k for k,m in zip(kd,kd0) for _ in range(m));assert len(K)==n+d+1 and K[d]<K[n]
    P=[C[i:i+dim] if rational else C[i:i+dim]+(Q(1),) for i in range(0,len(C),dim)]
    assert all(q[2]>0 for q in P)
    L=(d,n,K,(K[d],K[n]),(K[d],K[n]))
    def uv(t):
        z=boor(L,t)
        if z is None:return None
        assert z==cox(L,t)
        j,w=z; H=tuple(sum(P[i][a]*u for i,u in enumerate(w,j)) for a in range(3))
        assert H[2]>0
        return (H[0]/H[2],H[1]/H[2])
    return L,uv

def plane_inputs(x):
    p,dim,n,_=x['n']
    s=dict(d=p,dim=dim,n=n,mult=x['M'],c=x['C'],knots=x['K'],rational=x['flags'][1])
    C,uv=curve(s)
    O,N,X=map(F,x['plane']);Y=cross(N,X);d=inner(N,X)/inner(N,N)
    J=tuple(x-d*n for x,n in zip(X,N)); assert inner(J,N)==inner(Y,N)==0
    return C,uv,(O,N,X,Y,J)

def sqrt_iv(x):
    assert x>0
    z=2**180;lo=Q(isqrt((x.numerator*z*z)//x.denominator),z);hi=lo+Q(1,z)
    assert 0<lo and lo*lo<=x<hi*hi
    return lo,hi

def normalized_gap(u,v,O,X,Y,P):
    def recip(t,x):
        a,b=sqrt_iv(x);return sorted((t/a,t/b))
    out=[Q(0),Q(0)]
    for o,x,y,p in zip(O,X,Y,P):
        a,b=recip(u*x,inner(X,X));c,d=recip(v*y,inner(Y,Y));l,h=o-p+a+c,o-p+b+d
        out[0]+=Q(0) if l<=0<=h else min(l*l,h*h);out[1]+=max(l*l,h*h)
    return out

exec(compile(Path(__file__).with_name('curve_bound.inc').read_text(), 'curve_bound.inc', 'exec'))

result=[]
for e in json.load(sys.stdin):
    plane=[f for f in e['sides'] if 'input' in f]
    peer=[f for f in e['sides'] if 'peerInput' in f]
    p,=plane;p0=p['input'];q,=peer;q0=q['peerInput']
    assert p['points']==q['points'][::-1] and p['vertexWords']==q['vertexWords'][::-1]
    bp=[F(z)[0] for z in p0['p']];bs=[F(z)[0] for z in q0['par']]
    a,up,(O,N,X,Y,J)=plane_inputs(p0)
    b,us=curve(q0['uv'])
    guard, plain=shape(q0['grid'])
    assert guard=='periodicAxis' and plain is None
    grid=dict(q0['grid'],axis=[dict(v,periodic=False) for v in q0['grid']['axis']])
    problem,G=shape(grid)
    x=dict(edge=e['edge'],frame=e['frame'],planeFin=p['fin'],peerFin=q['fin'],peerSurface=q['surface'],
           peerPcurvePeriodic=q0['uv']['periodic'],peerPcurveDegree=b[0],peerGridPeriodic=[r['periodic'] for r in q0['grid']['axis']],
           peerGridDegrees=[r['degree'] for r in q0['grid']['axis']],nativePeriodicGuard=guard,canonicalDiagnosticRefusal=problem,
           shapeSHA256=sha256(json.dumps(q0,sort_keys=True,separators=(',',':')).encode()).hexdigest())
    if G is None:result.append(x);continue
    assert bp[0]<bp[1] and bs[0]<bs[1]
    assert b[0]==1 and not q0['uv']['rational']
    split=sorted({*bs,*[v for v in b[2] if bs[0]<v<bs[1]]})
    ends=[us(t) for t in split]
    assert all(v is not None for v in ends)
    # Each UV component is affine between adjacent degree-one knots.
    x['peerDomainEveryAffinePiece']=all(max(K[d],O0[0],E0[0])<=j<=min(K[n],O0[1],E0[1])
                                for row in ends for j,(d,n,K,O0,E0) in zip(row,G[0]))
    x['peerUvPieces']=len(split)-1
    T,V=([F(z) for z in q0[k]] for k in ('trim','fin'))
    assert V==[F(z) for z in p0['fin']][::-1]
    tEdge=word(e['edgeWord']); Vword=[word(v) for v in q['vertexWords']]; out=[]
    for h in (0,Q(1,4),Q(1,2),Q(3,4),1):
        U=up(bp[0]+h*(bp[1]-bp[0]));W=us(bs[1]-h*(bs[1]-bs[0]));assert U and W
        P=eval_grid(G,*W)
        paired={'fraction':str(h),'supportAdmitted':P is not None}
        if P is None:out.append(paired);continue
        assert P==eval_grid(G,*W,alternate=True)==direct(G,*W)
        rawPoint=tuple(o+U[0]*x+U[1]*y for o,x,y in zip(O,X,Y)); orthoPoint=tuple(o+U[0]*j+U[1]*y for o,j,y in zip(O,J,Y))
        dg=[d2(rawPoint,P),d2(orthoPoint,P)];lo,hi=normalized_gap(*U,O,J,Y,P)
        paired.update(rawVsEdge=cmp(dg[0],tEdge*tEdge),orthogonalVsEdge=cmp(dg[1],tEdge*tEdge),
            normalizedVsEdge=cmp(hi,tEdge*tEdge) if hi<tEdge*tEdge else cmp(lo,tEdge*tEdge) if lo>tEdge*tEdge else 0,
            approximatePairDistanceBinsMetres=[floorbin(v) if v>0 else None for v in dg]+[floorbin(lo) if lo>0 else None,floorbin(hi) if hi>0 else None])
        if h in (0,1):
            j=1-int(h); D=d2(P,V[j]);alt=d2(P,V[1-j]);
            paired.update(peerMatchesStoredTrim=P==T[j],peerMatchesOwnVertex=P==V[j],peerVsOwnVertexPrecision=cmp(D,Vword[j]**2),
                           peerVsReversedVertexPrecision=cmp(alt,Vword[1-j]**2),peerVertexDistanceBinMetres=floorbin(D) if D>0 else None)
        out.append(paired)
    assert x['peerDomainEveryAffinePiece']
    bounds=whole_affine_pair(a,b,G,bp,bs,up,us,O,N,X,Y,J,tEdge)
    result.append(x|{'comparison':out,'fullAffinePairBounds':bounds})
assert len(result)==2
print(json.dumps({'results':result},sort_keys=True,separators=(',',':')))
