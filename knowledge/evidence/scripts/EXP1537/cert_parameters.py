"""Bound the chart recurrence using exact native support boxes."""
from fractions import Fraction as F
from importlib.util import module_from_spec, spec_from_file_location
from math import inf, nextafter
from pathlib import Path
from collections import Counter
import json
import sys

from check_parameters import EDGE_IDS, charts, collect, cross, dot, sub

ts=spec_from_file_location('tensor',sys.argv[2])
T=module_from_spec(ts)
ts.loader.exec_module(T)
V=T.V
def iv(x):return F(x),F(x)
def hull(xs):
    a=list(xs)
    return min(a),max(a)
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def neg(a):return -a[1],-a[0]
def diff(a,b):return plus(a,neg(b))
def times(a,b):return hull(x*y for x in a for y in b)
def quot(a,b):
    assert b[0]*b[1]>0
    return times(a,(1/b[1],1/b[0]))
def absup(a):return max(map(abs,a))
def normsum(a):
    r=iv(0)
    for j in a:r=plus(r,j)
    return r
def idot(a,b):return normsum(times(x,y) for x,y in zip(a,b))
def icross(a,b):
    return [diff(times(a[(i+1)%3],b[(i+2)%3]),times(a[(i+2)%3],b[(i+1)%3])) for i in range(3)]
def sqiv(a):
    lo=F(0) if a[0]<=0<=a[1] else min(a[0]**2,a[1]**2)
    return lo,max(a[0]**2,a[1]**2)
def root(a):return V.root_bounds(a[0])[0],V.root_bounds(a[1])[1]
def result(a):return [nextafter(float(a[0]),-inf),nextafter(float(a[1]),inf)]
def bound(M):
    return [hull(row[i] for r in M for row in r) for i in range(len(M[0][0]))]
def at(M,u,v):return T.ev([T.ev(row,v)for row in M],u)
def deriv(M,k,span):
    W=M if k==0 else T.tr(M);n=len(W)-1
    N=[[T.mul(sub(y,x),n/span)for x,y in zip(a,b)]for a,b in zip(W,W[1:])]
    return N if k==0 else T.tr(N)

def check(r,bits):
    a=r['paramArchive'];s=r['raw'];q=collect(r)
    assert q['wholeArchiveSpan'] and a['tb']==a['tw']=='+' and a['cs']==1 and a['cp']==0
    cs,ts=a['cs'],a['wrap'];assert ts[0]==0 and ts[1]>0
    p=s['degree'];nu,nv=s['nu'],s['nv']
    assert not s['rat'] and s['dim']==3
    H=[[list(map(F,s['H'][(i*nv+j)*3:(i*nv+j+1)*3]))+[F(1)]for j in range(nv)]for i in range(nu)]
    U=[[F(k)for k,m in zip(x,y)for _ in range(m)] for x,y in zip(s['knots'],s['mult'])]
    O,A=list(map(F,s['O'])),list(map(F,s['A']));R=F(s['R']);A2=dot(A,A)
    assert A2>0 and R>0
    domains=[(k[d],k[n]) for k,d,n in zip(U,p,(nu,nv))]
    P=[list(map(F,x)) for x in a['xyz']]
    chord=[sub(y,x) for x,y in zip(P,P[1:])]
    lens=[root(iv(dot(d,d)))for d in chord]
    assert all(w[0]>0 for w in lens)
    normals=[];distance=[];contract=[]
    sites=[[F(x) for x in xy]for xy in charts(r,96,details=True)]
    scale=2**bits;h=F(1,scale)
    for j,((u,v),X) in enumerate(zip(sites,P)):
        u=F(round(u*scale),scale);v=F(round(v*scale),scale)
        first=j==0;last=j==len(P)-1
        lo,hi=u-h,u+h
        vl,vh=(domains[1][0],domains[1][0]+h) if first else (
               (domains[1][1]-h,domains[1][1]) if last else (v-h,v+h))
        span=[hi-lo,vh-vl]
        M=T.crop(H,U,p,lo,hi,vl,vh)
        assert M is not None, (r["edge"],j,lo,hi,vl,vh)
        G=[[[x]for x in row]for row in T.numerator(M,O,A,R)]
        if first or last:
            k=0 if first else -1
            assert G[0][k][0]*G[-1][k][0]<0
            d=[x[k][0] for x in deriv(G,0,span[0])]
            assert min(d)*max(d)>0
        else:
            d=sub(P[j+1],P[j-1]);assert dot(d,d)>0
            W=[[[dot(sub(x[:3],X),d)]for x in row]for row in M]
            J=[[(deriv(D,i,span[i]))for i in range(2)]for D in (G,W)]
            dC=[[at(elements,F(1,2),F(1,2))[0]for elements in row]for row in J]
            (a0,b0),(c0,d0)=dC;det=a0*d0-b0*c0;assert det
            B=[[d0/det,-b0/det],[-c0/det,a0/det]]
            jf=[[bound(elements)[0] for elements in row]for row in J]
            K=[[diff(iv(i==k),idot(list(map(iv,row)),[jf[l][k]for l in range(2)]))
                for k in range(2)]for i,row in enumerate(B)]
            cond=max(sum(absup(x) for x in row)for row in K)
            assert cond<1
            center=[at(g,F(1,2),F(1,2))[0]for g in (G,W)]
            for row,ks in zip(B,K):
                x=plus(iv(-dot(row,center)),idot(ks,[(-h,h),(-h,h)]))
                assert -h<x[0]<=x[1]<h
            contract.append(nextafter(float(cond),inf))
        if first or last:
            k=0 if first else -1
            Y=bound([[x[k]]for x in M])[:3]
            Md=[deriv(M,i,span[i])for i in range(2)]
            S=[bound([[x[k]]for x in g])[:3]for g in Md]
        else:
            Y=bound(M)[:3]
            S=[bound(deriv(M,i,span[i]))[:3]for i in range(2)]
        rr=[diff(x,iv(o))for x,o in zip(Y,O)]
        axial=quot(idot(rr,list(map(iv,A))),iv(A2))
        nC=[diff(d,times(axial,iv(k))) for k,d in zip(A,rr)]
        nB=icross(*S)
        n=icross(nB,nC)
        if (r['orient']['ordered'][0]!='B_SURFACE')!=(a['splineSense']!=a['cylinderSense']):
            n=list(map(neg,n))
        normals.append(n)
        rawdist=normsum(sqiv(diff(t,iv(j)))for j,t in zip(X,Y))
        distance.append(result(root(rawdist)))
    f=iv(cs);t=iv(a['cp'])
    for i,L in enumerate(lens):
        if i:
            n=normals[i]
            left=idot(n,list(map(iv,chord[i-1])));right=idot(n,list(map(iv,chord[i])))
            assert left[0]>0 and right[0]>0
            f=times(f,quot(times(left,L),times(right,lens[i-1])))
        t=plus(t,times(f,L))
    dt=diff(t,iv(ts[1])); assert dt[0]*dt[1]>0
    chord_delta=diff(normsum(lens),iv(ts[1]))
    return dict(h=r['h'],edge=r['edge'],code=r['code'],config=r['config'],
      archivedBounds=dict(chartRecords=len(P),matchingStartAndEndXYZ=q['wrapMatches'],
                          sameLRecords=q['llAnchors'],startEqualBase=q['baseMatch'],reverse=q['reverseWrapMatches']),
      boxes=len(P),maxInteriorContraction=max(contract),
      archivePointToRootMetres=distance,
      recurrenceMinusTrim=result(dt),unitScaleChordMinusTrim=result(chord_delta))

bits=int(sys.argv[4])
assert bits in (100,118)
a=[json.loads(x)for x in Path(sys.argv[3]).read_text().splitlines()]
c=[check(q,bits)for q in a if q['edge'] in EDGE_IDS and q['h'].startswith('86514282')]
assert len(c)==7
print(json.dumps(dict(bits=bits,records=c),separators=(',',':')))
