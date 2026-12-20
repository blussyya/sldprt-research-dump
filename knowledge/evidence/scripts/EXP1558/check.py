"""Compare scoped exact sections with binary64 rounding-bin witnesses."""
from collections import Counter
from fractions import Fraction as F
from math import inf,isqrt,nextafter
from pathlib import Path
import json
import struct
import sys

def f(w):return F(struct.unpack('<d',bytes.fromhex(w))[0])
def v(w):return list(map(f,w))
def add(a,b):return a[0]+b[0],a[1]+b[1]
def neg(a):return -a[1],-a[0]
def diff(a,b):return add(a,neg(b))
def mul(a,b):
    x=[p*q for p in a for q in b]
    return min(x),max(x)
def div(a,b):
    assert b[0]*b[1]>0
    return mul(a,(1/b[1],1/b[0]))
def sq(a):
    lo=F(0) if a[0]<=0<=a[1] else min(x*x for x in a)
    return lo,max(x*x for x in a)
def sumI(a):
    r=F(0),F(0)
    for z in a:r=add(r,z)
    return r
def dotI(a,b):return sumI(mul(x,y)for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def bin64(z):
    x=float(z)
    return (F(nextafter(x,-inf))+z)/2,(F(nextafter(x,inf))+z)/2
def bins(a):return list(map(bin64,a))
def ds(a,b):return max(a[0]-b[1],b[0]-a[1],F(0))
def nearest(x,z):
    a,b=bin64(z)
    even=(struct.unpack('<Q',struct.pack('<d',float(z)))[0]&1)==0
    return a<x<b or even and x in (a,b)
def nearest_root(x,z):
    a,b=bin64(z);assert a>0
    even=(struct.unpack('<Q',struct.pack('<d',float(z)))[0]&1)==0
    return a*a<x<b*b or even and x in (a*a,b*b)
def root(x,scale):
    assert x>=0
    q=isqrt((x.numerator*scale*scale)//x.denominator)
    return F(q,scale),F(q+1,scale)
def out(a):
    p,q=[x*10**30 for x in a]
    return [p.numerator//p.denominator,-((-q.numerator)//q.denominator)]

def test(r,bits):
    q=r['source'];C=v(q['centre']);r0,r1=map(f,q['radii'])
    labels=[p['ownerSurface']for p in r['finRoles']]
    P,D=(q['surface'][labels.index(k)]for k in ('PLANE','CYLINDER'))
    p,n=v(P['at']),v(P['axis']);o,a=v(D['at']),v(D['axis']);R=f(D['radius'])
    rmajor=R*R*dot(a,a)*dot(n,n)/dot(a,n)**2
    # Compare the alternative radius formula to the same chosen archived radial axis.
    x=v(q['x'])
    xx=dot(x,x);ax=dot(x,a)
    assert rmajor==R*R*xx/(xx-ax*ax/dot(a,a))
    ct=dot(n,[x-y for x,y in zip(p,o)])/dot(n,a)
    fixedD=[x+y*ct for x,y in zip(o,a)]
    centre=[nearest(j,k)for j,k in zip(fixedD,C)]
    fixed=[nearest_root(rmajor,r0),nearest(R,r1),*centre]
    aI,nI,pI,oI=bins(a),bins(n),bins(p),bins(o)
    den=dotI(aI,nI);assert (den[0]*den[1])>0
    u=div(mul(mul(sq(bin64(R)),sumI(map(sq,aI))),sumI(map(sq,nI))),sq(den))
    c=div(dotI(nI,[diff(q,w)for q,w in zip(pI,oI)]),den)
    C1=[add(i,mul(j,c))for i,j in zip(oI,aI)]
    scale=2**bits
    ROLD=bin64(r0);RNEW=(root(u[0],scale)[0],root(u[1],scale)[1])
    drops=[ds(ROLD,RNEW)]+[ds(bin64(q),w)for q,w in zip(C,C1)]
    return {**{k:r[k]for k in ('h','group','config','code','edge')},
      'fixedAdjacentSupportsRoundToStored':dict(major=fixed[0],minor=fixed[1],centre=centre,allFields=all(fixed)),
      'sourceBinsExcluded':dict(major=drops[0]>0,centre=[z>0 for z in drops[1:]],anyField=any(z>0 for z in drops)),
      'excludedBinSeparationsIn1e30Metres':[out((z,z)) for z in drops]}
def main():
    x=json.loads(Path(sys.argv[1]).read_text());p=json.loads(Path(sys.argv[3]).read_text())
    ok={(r['h'],r['edge'],r['config'])for r in p if r['status']=='exact plane-cylinder section'}
    rr=[test(r,int(sys.argv[2]))for r in x if (r['h'],r['edge'],r['config'])in ok]
    assert len(rr)==len(ok)==29
    print(json.dumps(rr,sort_keys=True,separators=(',',':')))
main()
