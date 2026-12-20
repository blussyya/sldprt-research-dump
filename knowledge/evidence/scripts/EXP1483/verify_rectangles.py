"""Prove plane intersection root brackets from stored homogeneous words."""
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path
import struct
import sys

F=lambda h:Fraction(struct.unpack('<d',bytes.fromhex(h))[0])
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
T=lambda a:list(map(list,zip(*a)))
zfloor=lambda x:math.floor(x*10**21)


def insert(A,U,p,x):
    k=max(i for i,t in enumerate(U) if t<=x)
    n=len(A)-1
    s=U.count(x)
    B=[]
    for i in range(n+2):
        if i<=k-p:B.append(A[i])
        elif i>=k-s+1:B.append(A[i-1])
        else:
            alpha=(x-U[i])/(U[i+p]-U[i])
            B.append([(1-alpha)*a+alpha*b for a,b in zip(A[i-1],A[i])])
    V=U[:]
    V.insert(k+1,x)
    return B,V


def clip(A,U,p,a,b):
    lo,hi=U[p],U[len(A)]
    if not lo<=a<b<=hi:return None
    if any(a<x<b and i+p<len(U)and x==U[i+p]for i,x in enumerate(U)):return None
    for x in (a,b):
        if lo<x<hi:
            while U.count(x)<p+1:A,U=insert(A,U,p,x)
    start=max(i for i,x in enumerate(U) if x==a)-p
    end=U.index(b)-1
    if not 0<=start<=end<len(A):return None
    return A[start:end+1]


def check(data,old):
    if data.get('refused'):return {'exact':'unresolved native record'}
    if old is None or old['status']!='certified box':
        return {'exact':'no numerical box'}
    r={s['type']:s for s in data['supports']}
    b,p=r['B_SURFACE'],r['PLANE']
    if b['closed']:return {'exact':'closed or periodic surface'}
    m,n=b['grid'];dim=b['dim'];u,v=b['degrees']
    raw=[F(x)for x in b['controls']]
    if len(raw)!=m*n*dim or dim!=(4 if b['rational']else 3):return {'exact':'unexpected native grid'}
    N=list(map(F,p['n']));O=list(map(F,p['p']));D=dot(N,O)
    if not any(N):return {'exact':'zero plane normal'}
    C=[]
    for i in range(m):
        line=[]
        for j in range(n):
            q=raw[(i*n+j)*dim:(i*n+j+1)*dim]
            w=q[-1]if b['rational']else Fraction(1)
            if w<=0:return {'exact':'nonpositive weight'}
            line.append(dot(N,q[:3])-w*D)
        C.append(line)
    U=[]
    for (mult,ks),d,c in zip(b['countKnots'],(u,v),(m,n)):
        if len(ks)!=len(mult)or any(t<0 for t in mult) or any(h is None and m for h,m in zip(ks,mult)):
            return {'exact':'knot count not admissible'}
        # A slot of multiplicity zero contributes no occupied knot.
        x=[(F(t),m)for t,m in zip(ks,mult)if m]
        if any(a[0]>=b[0] for a,b in zip(x,x[1:])):
            return {'exact':'knot values not increasing'}
        k=[t for t,f in x for _ in range(f)]
        if len(k)!=c+d+1:return {'exact':'expanded knot count mismatch'}
        U.append(k)
    dim0=old['i'];dim1=1-dim0
    deg=[u,v]
    bounds=[Fraction(old[name])for name in ('y0','y1','a','b')]
    free=clip(C if dim1==0 else T(C),U[dim1][:],deg[dim1],*bounds[:2])
    if free is None:return {'exact':'free-coordinate restriction refused'}
    box=clip(T(free),U[dim0][:],deg[dim0],*bounds[2:])
    if box is None:return {'exact':'root-coordinate restriction refused'}
    slopes=[b-a for x,y in zip(box,box[1:])for a,b in zip(x,y)]
    if not slopes:return {'exact':'no root-axis derivative'}
    if min(slopes)>0 and max(box[0])<0 and min(box[-1])>0:
        sign=1
        lo=min(slopes);edge=min(-max(box[0]),min(box[-1]))
    elif max(slopes)<0 and min(box[0])>0 and max(box[-1])<0:
        sign=-1
        lo=-max(slopes);edge=min(min(box[0]),-max(box[-1]))
    else:return {'exact':'no exact strict root certificate'}
    out={'exact':'strict signed numerator','axis':dim0,'sign':sign,
         'minDifferenceZeptounits':zfloor(lo),'endRowMarginZeptounits':zfloor(edge),
         'restrictedGrid':[len(box),len(box[0])]}
    for k in ('boundErr','orientation','sampleCount','held','heldErr','outside','otherRoot'):
        out[k]=old[k]
    return out

priors={(r['h'],r['edge']):r for r in map(json.loads,Path(sys.argv[2]).open())}
for i,row in enumerate(map(json.loads,Path(sys.argv[1]).open())):
    print(json.dumps({**{k:row[k]for k in ('h','edge','code','group','curve')},
                      **check(row,priors.get((row['h'],row['edge'])))},separators=(',',':')))
