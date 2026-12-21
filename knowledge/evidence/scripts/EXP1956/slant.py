from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from math import isfinite, nextafter, inf, isqrt
import json
import lzma
import struct
import sys

residual={}
for line in lzma.open(sys.argv[1],'rt'):
    h,s,f,spans=json.loads(line)
    residual[h,s,f]=set(q for a,b,k,_ in spans if k=='INTERSECTION_DATA.values' for q in range(a,b))
def words(h):return tuple(h[i:i+16] for i in range(0,len(h),16))
@cache
def raw(w):return struct.unpack('>d',bytes.fromhex(w))[0]
@cache
def val(w):return Q(raw(w))
def regular(w):return w!='c2bc928f996e0000' and isfinite(raw(w))
@cache
def cell(w):
    x=raw(w)
    return ((Q(nextafter(x,-inf))+Q(x))/2,(Q(nextafter(x,inf))+Q(x))/2)
def add(a,b):return tuple(map(sum,zip(a,b)))
def sub(a,b):return a[0]-b[1],a[1]-b[0]
def mul(a,b):
    u=[x*y for x in a for y in b]
    return min(u),max(u)
def sq(a):
    u=[x*x for x in a]
    return (0 if a[0]<=0<=a[1] else min(u),max(u))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def ivdot(a,b):
    out=(Q(0),Q(0))
    for x,y in zip(a,b):out=add(out,mul(x,y))
    return out
def ivcross(a,b):
    return [sub(mul(a[(i+1)%3],b[(i+2)%3]),mul(a[(i+2)%3],b[(i+1)%3])) for i in range(3)]
def ivnorm(a):
    out=(Q(0),Q(0))
    for x in a:out=add(out,sq(x))
    return out
def deg(x):return (x,x)
def overlaps(x):return x[0]<=0<=x[1]
def enclosed(x,w):
    a,b=cell(w)
    return a<x[0] and x[1]<b
def root(x,k):
    i=isqrt((x.numerator<<(2*k))//x.denominator); d=1<<k
    return Q(i,d),Q(i+1,d)
def inv(a):
    assert a[0]>0
    return 1/a[1],1/a[0]

q=json.load(sys.stdin)
counts=Counter()
summary=defaultdict(Counter)
matches=[]
record_hashes=[]
for f in q:
    k=f['h'],f['stream'],f['frame']
    for c in f.get('curves',[]):
        n=c['count']; offset,end,d=c['data']
        if c['kind']!=4 or end-offset!=32*n:continue
        xyz=words(c['chart'][2]); data=words(d)
        for slot,C in enumerate(c['carriers']):
            if C['type']!='CONE' or sum(j['id']==C['id'] for j in c['carriers'])!=1:continue
            fields=C['scalar']
            required=['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle']
            if not all(j in fields for j in required):
                counts['missingTypedFields']+=1;continue
            o,ax,X,r,si,co=[words(fields[j][2]) for j in required]
            if not all(regular(w) for arr in [o,ax,X,r,si,co] for w in arr):
                counts['nonfiniteOrNullFrame']+=1;continue
            A=list(map(val,ax)); XX=list(map(val,X)); O=list(map(val,o)); r,si,co=[val(a[0]) for a in [r,si,co]]
            a2=dot(A,A)
            if not(a2>0 and dot(XX,XX)>0 and co>0 and si and r>=0):
                counts['degenerateFrame']+=1;continue
            invA=inv(root(a2,224))
            invA2=inv(root(a2,256))
            hasRows=False
            for row in range(n):
                pos=offset+8*(4*row+2*slot+1); target=data[4*row+2*slot+1]
                if not all(z in residual[k] for z in range(pos,pos+8)):continue
                counts['coarseOrderedConeV']+=1
                summary[k]['coarse']+=1
                p=xyz[3*row:3*row+3]
                if not regular(target) or not raw(target) or not all(map(regular,p)):
                    counts['nullNonfiniteOrZero']+=1;continue
                hasRows=True
                d0=[val(v)-a for v,a in zip(p,O)]
                h0=dot(d0,A)
                if not h0:
                    counts['zeroHeight']+=1;continue
                counts['rowsCompared']+=1
                for sense in [1,-1]:
                    dheight=[mul(deg(sense*h0),u) for u in [invA,invA2]]
                    candidates=[[mul(v,deg(1/co)) for v in dheight], [deg(sense*h0/co)]*2, [deg(sense*h0/(a2*co))]*2]
                    for method,(v0,v1) in zip(['unit-axis slant','raw-dot slant','affine-axis slant'],candidates):
                        if not(enclosed(v0,target) and enclosed(v1,target)):continue
                        ivp=[sub(cell(v),deg(a)) for v,a in zip(p,O)]
                        p2=ivnorm(ivcross(ivp,list(map(deg,A))))
                        v=cell(target)
                        inferred=add(deg(r),mul(v,deg(si)))
                        base=mul(sq(inferred),deg(a2))
                        radial=inferred[0]>0 and overlaps(sub(p2,base))
                        wrongCol=any(j!=2*slot+1 and regular(w) and enclosed(v1,w) for j,w in enumerate(data[4*row:4*row+4]))
                        wrongRow=any(0<=m<n and regular(data[4*m+2*slot+1]) and enclosed(v1,data[4*m+2*slot+1]) for m in [row-1,row+1])
                        shifted=[]
                        for shift in [-4,-2,2,4]:
                            q2=pos-offset+shift
                            if 0<=q2 and q2+8<=end-offset:
                                w2=c['data'][2][2*q2:2*(q2+8)]
                                shifted.append([shift,regular(w2) and enclosed(v1,w2)])
                        axial=any(enclosed(vv,target) for vv in [deg(sense*h0),deg(sense*h0/a2),dheight[1]])
                        matches.append([*k,c['id'],C['id'],slot,row,pos,method,sense,radial,wrongCol,wrongRow,shifted,axial])
            if hasRows:counts['recordsCompared']+=1
d={'scope':dict(counts),'perFrame':[[*k,dict(v)] for k,v in sorted(summary.items())],
   'strictSlantHypothesisComparisons':matches}
print(json.dumps(d,separators=(',',':'),sort_keys=True))
