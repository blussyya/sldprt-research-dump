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
mode=sys.argv[1]
if mode!='net':
    for line in lzma.open(mode,'rt'):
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

from bisect import bisect_right

def shape(s):
    p,n,d=s['degree'],s['n'],s['dim']
    v,k=[words(s[z][2]) for z in ['controls','knots']]
    assert len(v)==n*d
    if d!=(4 if s['rational'] else 3) or not 0<p<n:return None
    if not all(regular(w) for w in v+k):return None
    ks=list(map(val,k));mult=s['mults']
    if len(ks)!=len(mult) or any(a>=b for a,b in zip(ks,ks[1:])) or not all(0<m<=p+1 for m in mult):return None
    ext=tuple(x for x,m in zip(ks,mult) for _ in range(m))
    if len(ext)!=p+n+1 or ext[p]>=ext[n]:return None
    v=list(map(val,v))
    ctrl=tuple(tuple(v[j:j+d])+(tuple() if d==4 else (Q(1),)) for j in range(0,len(v),d))
    if not all(r[3]>0 for r in ctrl):return None
    return p,n,ext,ctrl

def eval_curve(s,u):
    p,n,k,ctrl=s
    if not k[p]<=u<=k[n]:return None
    i=min(n-1,bisect_right(k,u)-1)
    if i<p or k[i]>=k[i+1]:return None
    live=[list(r) for r in ctrl[i-p:i+1]]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            a=i-p+j
            den=k[i+1+j-r]-k[a]
            assert den>0
            t=(u-k[a])/den
            live[j]=[q+t*(v-q) for q,v in zip(live[j-1],live[j])]
    @cache
    def basis(j,d):
        if not d:return Q(i==j)
        a,b=k[j+d]-k[j],k[j+d+1]-k[j+1]
        return ((u-k[j])*basis(j,d-1)/a if a else Q(0))+((k[j+d+1]-u)*basis(j+1,d-1)/b if b else Q(0))
    bs=[basis(j,p) for j in range(i-p,i+1)]
    alt=[sum(w*ctrl[j][a] for j,w in enumerate(bs,i-p)) for a in range(4)]
    assert live[-1]==alt and alt[3]>0
    return tuple(x/alt[3] for x in alt[:3])

counts=Counter();refusals=Counter();hits=[];scope=[];rejected=[];profiles={};periodicCounts=Counter();periodicRows=[];controls=[]
from pathlib import Path
old=Path(sys.argv[2]).read_bytes()
assert sha256(old).hexdigest()=='11e7087bb743c41e5bfc93f02a0bb262b093125ccdbdb3284b5f5047da319788'
anchors={(h,i,j,c,slot,row):[a,z,s,p] for h,i,j,a,z,c,s,p,slot,row in json.loads(old)['proposedHalfOpenWords']}
assert len(anchors)==6
def where(x,w):
    a,b=cell(w)
    return -1 if x<a else 1 if x>b else 0
for f in json.load(sys.stdin):
    k=f['h'],f['stream'],f['frame']
    companionCount=Counter(c['dataId'] for c in f.get('curves',[]))
    chartCount=Counter(c['chartId'] for c in f.get('curves',[]))
    for c in f.get('curves',[]):
        n=c['count']; a,z,d=c['data']
        if c['kind']!=4 or z-a!=32*n:continue
        xyz,arr=words(c['chart'][2]),words(d)
        for slot,C in enumerate(c['carriers']):
            if C['type']!='SWEPT_SURF' or C['profile'] is None:continue
            counts['typedRecords']+=1
            periodic=C['profile']['periodic']
            if not periodic:
                for j in range(n):
                    key=(*k,c['id'],slot,j)
                    if key not in anchors:continue
                    start,end,host,profile=anchors.pop(key)
                    assert host==C['id'] and profile==C['child'][0] and start==a+8*(4*j+2*slot+1) and end==start+8
                    sh=shape(C['profile']); D=list(map(val,words(C['scalar']['sweep'][2])))
                    assert sh and dot(D,D)==1
                    uw,vw=arr[4*j+2*slot:4*j+2*slot+2]; pp=xyz[3*j:3*j+3]
                    u,v=val(uw),val(vw); g=eval_curve(sh,u)
                    assert g is not None and all(enclosed(deg(r+v*x),w) for r,x,w in zip(g,D,pp))
                    assert enclosed(deg(dot(D,[val(w)-x for w,x in zip(pp,g)])),vw)
                    controls.append([*key,start])
                continue
            periodicCounts['typedPeriodicRecords']+=1
            available=[j for j in range(n) if all(i in residual[k] for i in range(a+8*(4*j+2*slot+1),a+8*(4*j+2*slot+2)))]
            periodicCounts['coarseVAllPeriodic']+=len(available)
            sh=shape(C['profile'])
            A=words(C['scalar']['sweep'][2])
            if not all(map(regular,A)) or not sh:
                reason='invalidLiteralPeriodicLayout'
                refusals[reason]+=1
                rejected.append([*k,c['id'],C['id'],C['child'][0],slot,reason])
                continue
            D=list(map(val,A)); dd=dot(D,D)
            if not dd or companionCount[c['dataId']]!=1 or chartCount[c['chartId']]!=1:
                refusals['zeroSweepOrAliasedArrays']+=1;continue
            h=[dot(D,p[:3])/p[3] for p in sh[3]]
            anchor=[x/sh[3][0][3] for x in sh[3][0][:3]]
            difference=[tuple(x/p[3]-a for x,a in zip(p[:3],anchor)) for p in sh[3]]
            identity=[sh[0],sh[1],[[str(x) for x in sh[2]],[list(map(str,p)) for p in difference],
                                     [str(p[3]/sh[3][0][3]) for p in sh[3]]]]
            profiles[tuple([*k,C['child'][0]])]=sha256(json.dumps(identity,separators=(',',':')).encode()).hexdigest()
            flat=all(x==h[0] for x in h)
            counts['homogeneousProfileProjectionConstant' if flat else 'homogeneousProfileProjectionVaries']+=1
            report=Counter()
            for row in range(n):
                pos=a+8*(4*row+2*slot+1); uw,vw=arr[4*row+2*slot:4*row+2*slot+2]; pp=xyz[3*row:3*row+3]
                if mode!='net' and not all(i in residual[k] for i in range(pos,pos+8)):continue
                report['coarseV']+=1
                if not all(map(regular,[uw,vw,*pp])) or not raw(vw):
                    report['nullNonfiniteOrZero']+=1;continue
                u,v=val(uw),val(vw); p=list(map(val,pp))
                g=eval_curve(sh,u)
                projection=None
                if g is None:
                    report['outOfNativeUDomain']+=1
                else:
                    report['independentBoorAgrees']+=1
                    projection=dot(D,[q-r for q,r in zip(p,g)])/dd
                if flat:
                    x=(dot(D,p)-h[0])/dd
                    if projection is not None:assert x==projection
                    projection=x;report['globalProjectionAvailable']+=1
                if projection is None:continue
                if not enclosed(deg(projection),vw):
                    report['literalSweepProjectionMiss']+=1;continue
                report['strictOrderedV']+=1
                full=bool(g) and all(enclosed(deg(r+v*d),w) for r,d,w in zip(g,D,pp))
                if full:report['fullRoundedXYZ']+=1
                if g is None:report['projectedVWithoutInDomainU']+=1
                if g is not None:
                    wrong=eval_curve(sh,v)
                    swapped=bool(wrong) and all(enclosed(deg(r+u*d),w) for r,d,w in zip(wrong,D,pp))
                    if swapped:report['swappedFullRoundedXYZ']+=1
                    shiftedU=[eval_curve(sh,u+(sh[2][sh[1]]-sh[2][sh[0]])*side) for side in [-1,1]]
                    if any(x is not None for x in shiftedU):report['periodShiftRemainsInDomain']+=1
                wrongSlot=any(j!=2*slot+1 and regular(w) and enclosed(deg(projection),w) for j,w in enumerate(arr[4*row:4*row+4]))
                wrongSign=enclosed(deg(-projection),vw)
                shift=[]
                for shft in [-4,-2,2,4]:
                    o=2*(pos-a+shft)
                    if 0<=o<=len(d)-16:
                        w=d[o:o+16];shift.append([shft,regular(w) and enclosed(deg(projection),w)])
                wrongRow=any(0<=r<n and regular(arr[4*r+2*slot+1]) and enclosed(deg(projection),arr[4*r+2*slot+1]) for r in [row-1,row+1])
                xyzSigns=[where(r+v*b,w) for r,b,w in zip(g,D,pp)] if g is not None else None
                hits.append([*k,c['id'],C['id'],C['child'][0],slot,row,pos,dd==1,flat,full,wrongSlot,wrongSign,shift,wrongRow,xyzSigns])
            scope.append([*k,c['id'],C['id'],C['child'][0],slot,dd==1,flat,dict(report)])
            counts.update(report)
assert not anchors and len(controls)==6
assert periodicCounts=={'typedPeriodicRecords':4,'coarseVAllPeriodic':88}
print(json.dumps({'rootedNonperiodicControls':controls,'periodicCounts':periodicCounts,'counts':dict(counts),'refusals':dict(refusals),'scope':scope,'hits':hits,'rejected':rejected,'profileSignatures':[[*k,v] for k,v in sorted(profiles.items())]},separators=(',',':'),sort_keys=True))
