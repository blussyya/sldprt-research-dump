"""Independently enclose the positive sample angles with rational series bounds."""
from fractions import Fraction as F
from functools import cache
import json
from math import inf, nextafter
from struct import unpack
import sys


def add(a,b):
    return a[0]+b[0],a[1]+b[1]


def scl(a,k):
    x,y=a[0]*k,a[1]*k
    return min(x,y),max(x,y)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def spell(q):
    raw=bytes.fromhex(q['word'])
    assert len(raw)==q['end']-q['at'] and len(raw)%8==0
    return unpack('>'+str(len(raw)//8)+'d',raw)


def series(x,n):
    if x<0:return scl(series(-x,n),-1)
    assert x<=F(1,2) and n%2==0
    # Positive alternating terms decrease. The even partial sum is low;
    # adding its next term is an exact upper bound of atan(x).
    xx=x*x; p=x; s=F(0)
    for j in range(n):
        s+=p/(2*j+1);p*=-xx
    return s,s+p/(2*n+1)


@cache
def pi(n):
    return add(scl(series(F(1,5),n),16),scl(series(F(1,239),n),-4))


def atan(x,n):
    if x<0:return scl(atan(-x,n),-1)
    if x>1:return add(scl(pi(n),F(1,2)),scl(atan(1/x,n),-1))
    if x>F(1,2):return add(scl(pi(n),F(1,4)),series((x-1)/(x+1),n))
    return series(x,n)


def atan2(y,x,n):
    assert x and y
    a=atan(y/x,n)
    if x>0:return a
    return add(a,scl(pi(n),1 if y>0 else -1))


claimed={}
for r in json.load(open(sys.argv[1]))['rows']:
    h,i,j,c,s,d,slot,k,kind,sense,turn,offset,check,d1,d2=r
    key=h,i,j,c,d,slot,k
    assert key not in claimed
    claimed[key]=s,kind,sense,turn,offset,d1,d2
verified=[]
for f in json.load(sys.stdin):
    k=f['h'],f['stream'],f['frame']
    cs={r['index']:r for r in f['C']};ds={r['index']:r for r in f['data']}
    for key in [key for key in claimed if key[:3]==k]:
        _,_,_,c,d,slot,j=key
        s,kind,sense,turn,offset,d1,d2=claimed.pop(key)
        assert (f['streamDigest'],f['expandedDigest'])==(d1,d2)
        r=cs[c];a=ds[d]
        assert a['refs']==[['INTERSECTION',c,'intersection_data']] and a['type']==4
        tx=r['surfaces'][slot]
        assert tx['index']==s and tx['kind']==kind
        v=tx['values'];o=tuple(map(F,v['pvec']));z=tuple(map(F,v['axis']));x=tuple(map(F,v['x_axis']));y=cross(z,x)
        assert dot(z,z)==1 and dot(x,x)==dot(y,y)>0 and dot(x,x)!=1 and dot(z,x)==0
        p=spell(r['chart']['position'])[3*j:3*j+3]
        op=tuple(F(u)-v for u,v in zip(p,o)); px,py=dot(op,x),dot(op,y)
        raw=spell(a['values']); col=2*slot
        assert a['values']['at']+8*(4*j+col)==offset
        f64=raw[4*j+col]; val=F(f64)
        bin_min=(F(nextafter(f64,-inf))+val)/2
        bin_max=(F(nextafter(f64,inf))+val)/2
        for n in (44,64,96):
            low,high=add(scl(atan2(py,px,n),sense),scl(pi(n),2*turn))
            if bin_min<low<=high<bin_max:
                verified.append([*key,offset,n]);break
        else:raise ValueError('series interval misses exact rounding bin '+repr(key))
assert not claimed and len(verified)==27
print(json.dumps(sorted(verified),separators=(',',':')))
