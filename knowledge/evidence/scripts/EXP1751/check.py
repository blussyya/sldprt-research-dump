from collections import Counter
from fractions import Fraction as F
import json
from math import inf, isfinite, isqrt, nextafter
from pathlib import Path
from struct import iter_unpack, unpack
import sys

from mpmath import iv
from mpmath.libmp import to_rational

iv.dps=int(sys.argv[2])
src=Path(sys.argv[1]).read_text().split('\nclaimed={}')[0]
rigorous={}
exec(compile(src,sys.argv[1],'exec'),rigorous)
exact_atan2=rigorous['atan2']
pi=rigorous['pi']
add=rigorous['add']
scl=rigorous['scl']
dot=rigorous['dot']
cross=rigorous['cross']


def qiv(a):
    return iv.mpf(a.numerator)/a.denominator


def raw(x):
    data=bytes.fromhex(x['word'])
    assert len(data)==x['end']-x['at']
    return data


def values(b):
    return tuple(v[0] for v in iter_unpack('>d',b))


def rounding_bin(x):
    v=F(x)
    return (F(nextafter(x,-inf))+v)/2,(F(nextafter(x,inf))+v)/2


def inside(b,v):
    l,r=rounding_bin(v)
    return l<b[0]<=b[1]<r


def bounds(t):
    return tuple(F(*to_rational(x)) for x in t._mpi_)


def strict_frame(s):
    v=s['raw']
    O,A,X=(tuple(map(F,values(raw(v[k])))) for k in ('centre','axis','x_axis'))
    Y=cross(A,X)
    R,r=(F(values(raw(v[k]))[0]) for k in ('major_radius','minor_radius'))
    if not(dot(A,A)==dot(X,X)==dot(Y,Y)==1 and dot(A,X)==0 and R>r>0):
        return None
    return O,A,X,Y,R


def polar(P,S):
    O,A,X,Y,R=S
    op=tuple(p-o for p,o in zip(P,O,strict=True))
    px,py,pz=dot(op,X),dot(op,Y),dot(op,A)
    q=px*px+py*py
    u=iv.atan2(qiv(py),qiv(px)) if px and py else None
    v=iv.atan2(qiv(pz),iv.sqrt(qiv(q))-qiv(R)) if pz and q and q!=R*R else None
    return (u,v), (px,py,pz,q,R)


def series_interval(p,i,n):
    x,y,z,q,R=p
    if i==0:
        return exact_atan2(y,x,n)
    S=1<<256
    a=isqrt((q*S*S).numerator//(q*S*S).denominator)
    lo,hi=F(a,S)-R,F(a+1,S)-R
    assert (lo+R)**2<=q<=(hi+R)**2 and lo*hi>0
    p,q=exact_atan2(z,lo,n),exact_atan2(z,hi,n)
    return min(p[0],q[0]),max(p[1],q[1])


counts=Counter()
rows=[]
for f in json.load(sys.stdin):
    D={x['index']:x for x in f['C']}
    for t in f['data']:
        s=t['refs']
        assert len(s)==1 and s[0][0::2]==['INTERSECTION','intersection_data']
        c=D[s[0][1]]
        su=c['surfaces']
        if all(s['kind']!='TORUS' for s in su):
            continue
        assert t['type']==4
        C=c['chart']
        n=C['n']
        coords=values(raw(C['position']))
        uv_bytes=raw(t['values'])
        uv=values(uv_bytes)
        assert len(coords)==n*3 and len(uv) in (4*n,4*(n+1))
        assert C['parsedXYZMatches'] and n==C['chartCount']
        frames=[]
        for v in su:
            if v['kind']=='TORUS':
                frames.append(strict_frame(v))
                counts['torus slot rows']+=n
                if not frames[-1]:
                    counts['nonorthonormal or non-ring slot rows']+=n
            else:
                frames.append(None)
        for j in range(n):
            P=tuple(map(F,coords[3*j:3*j+3]))
            obs=uv[4*j:4*j+4]
            poles=[polar(P,S) if S else ((None,None),None) for S in frames]
            all_tests=[]
            for slot,(polar_pair,_) in enumerate(poles):
                matches=[]
                for i,theta in enumerate(polar_pair):
                    if theta is None:
                        if frames[slot]:counts['axis zero or radius equality '+('U','V')[i]]+=1
                        continue
                    counts['comparable '+('U','V')[i]]+=1
                    for sign in (1,-1):
                        for turn in (-2,-1,0,1,2):
                            b=bounds(sign*theta+2*turn*iv.pi)
                            for col,x in enumerate(obs):
                                if isfinite(x) and 0<abs(x)<16 and inside(b,x):
                                    matches.append((i,sign,turn,col,b))
                all_tests.append(matches)
            for slot,candidates in enumerate(all_tests):
                for i,sign,turn,col,b in candidates:
                    if col!=2*slot+i:
                        counts['unordered candidate']+=1
                        continue
                    if any(col==alt[3] and (j!=slot or alt[:4]!=(i,sign,turn,col)) for j,mm in enumerate(all_tests) for alt in mm):
                        counts['ambiguous angle, surface or turn']+=1
                        continue
                    x=obs[col]
                    px,py,pz,q,R=poles[slot][1]
                    swapped=iv.atan2(qiv(px),qiv(py)) if i==0 else iv.atan2(iv.sqrt(qiv(q))-qiv(R),qiv(pz))
                    counts['swapped axes controls']+=10
                    if any(inside(bounds(sa*swapped+2*turn_alt*iv.pi),x) for sa in (1,-1) for turn_alt in (-2,-1,0,1,2)):
                        counts['swapped axes candidate']+=1
                        continue
                    if obs.count(x)!=1:
                        counts['duplicated companion word']+=1
                        continue
                    off=(4*j+col)*8
                    target=uv_bytes[off:off+8]
                    alt=[uv_bytes[k:k+8] for delta in (-8,-4,-2,2,4,8) if 0<=(k:=off+delta)<=len(uv_bytes)-8]
                    if any(isfinite(y) and 0<abs(y)<16 and inside(b,y) for y in [unpack('<d',target)[0]]+[unpack('>d',a)[0] for a in alt]):
                        counts['shift or endian candidate']+=1
                        continue
                    for terms in (44,64,96):
                        cert=add(scl(series_interval(poles[slot][1],i,terms),sign),scl(pi(terms),2*turn))
                        if inside(cert,x):
                            break
                    else:
                        raise AssertionError('independent interval did not confirm a sample')
                    counts['certified '+('U','V')[i]]+=1
                    rows.append([f['h'],f['config'],f['code'],f['stream'],f['frame'],f['streamDigest'],f['expandedDigest'],c['index'],C['index'],t['index'],su[slot]['index'],slot,j,i,sign,turn,t['values']['at']+off,terms,len(alt)])
print(json.dumps({'counts':counts,'rows':rows},sort_keys=True,separators=(',',':')))
