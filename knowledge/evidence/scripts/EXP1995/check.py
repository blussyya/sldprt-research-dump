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

def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def scl(a,s):return tuple(t*s for t in a)
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def sign(n):return int(n>0)-int(n<0)
def strict_or_excluded(v,w):
    a,b=cell(w)
    if b<v[0] or v[1]<a:return 'excluded'
    if a<v[0]<=v[1]<b:return 'strict'
    return 'overlap'
def projection(w,X,Y):
    xx,yy,xy=dot(X,X),dot(Y,Y),dot(X,Y)
    det=xx*yy-xy*xy
    assert det>0
    p,q=dot(w,X),dot(w,Y)
    return ((yy*p-xy*q)/det,(xx*q-xy*p)/det)
def raw_atoms(s,keys):
    if not all(k in s for k in keys):return None
    m=[words(s[k][2]) for k in keys]
    if any(not regular(w) for r in m for w in r):return None
    return [tuple(map(val,r)) for r in m]
def cone_signs(P,cone):
    m=raw_atoms(cone,['pvec','axis','radius','sin_half_angle','cos_half_angle'])
    if not m:return None
    o,d,(r,),(si,),(co,)=m; W=minus(P,o); sd=dot(d,d)
    if not(sd>0 and co>0 and r>=0 and si):return None
    h=dot(W,d);rr=dot(W,W)-h*h/sd
    assert rr>=0
    unitH=mul(deg(h),inv(root(sd,240)))
    out=[]
    for s in [1,-1]:
        rad=add(deg(r),mul(unitH,deg(s*si/co)))
        out.append('otherNappe' if rad[0]<=0 else strictSign(sub(deg(rr),sq(rad))))
    return out
def strictSign(x):return 1 if x[0]>0 else -1 if x[1]<0 else 0

prior={(f['h'],f['stream'],f['frame']):f for f in json.load(lzma.open(sys.argv[2]))['frames']}
ctr=Counter(); hit=[]; cases=[]; source_summaries=[]; diag=Counter(); controls=Counter(); observations=[]
for f in json.load(sys.stdin):
    k=f['h'],f['stream'],f['frame']
    old=prior.pop(k)
    assert old['streamDigest']==f['streamDigest'] and old['expandedDigest']==f['expandedDigest']
    records={r['curve']:r for r in old['records']}
    sources=set();C=Counter()
    for c in f['curves']:
        d=records.pop(c['id'])
        assert [d['chart'],d['data'],d['uvType'],d['sampleCount'],d['surfaceOrder'],d['dataRange'],d['positionRange']]==[
            c['chartId'],c['dataId'],c['kind'],c['count'],c['support'],c['data'][:2],c['chart'][:2]]
        if c['kind']!=4 or d['extraTupleCount'] or sorted(x['type'] for x in c['carriers'])!=['CONE','PLANE']:continue
        ctr['candidateRecords']+=1
        n=c['count']; offset,end,hexwords=c['data']; vs=words(hexwords); xyz=words(c['chart'][2])
        slot=next(j for j,t in enumerate(c['carriers']) if t['type']=='PLANE')
        plane=c['carriers'][slot]
        m=raw_atoms(plane['scalar'],['pvec','normal','x_axis'])
        if m is None:
            ctr['missingTypedPlane']+=1;continue
        O,N,X=m;nn=dot(N,N); xn=dot(X,N);Y=cross(N,X)
        if not (nn>0 and dot(Y,Y)>0):
            ctr['degeneratePlaneFrame']+=1;continue
        XP=minus(X,scl(N,xn/nn))
        assert dot(N,XP)==dot(N,Y)==dot(XP,Y)==dot(X,Y)==0
        xlen,ylen=(root(dot(t,t),240) for t in [XP,Y])
        ctr['skewRecords' if xn else 'orthogonalControlRecords']+=1
        for i in range(n):
            k0=4*i+2*slot
            off=offset+8*k0
            old=vs[k0:k0+2]; points=xyz[3*i:3*i+3]
            coarse=[all(j in residual[k] for j in range(off+8*z,off+8*z+8))for z in [0,1]]
            if not all(map(regular,[*old,*points])) or not all(raw0!=0 for raw0 in map(raw,old)):
                C['nonfiniteNullOrZero']+=1;continue
            if xn and not any(coarse):continue
            P=tuple(map(val,points));W=minus(P,O)
            rawResidual=dot(W,N)
            if not xn:
                for q0 in d['exactPlaneReconstructionRows'].get(str(slot),[]):
                    if q0!=i:continue
                    u,v=projection(W,X,Y)
                    assert rawResidual==0 and [u,v]==list(map(val,old))
                    ctr['rootedOrthogonalExactRows']+=1
                continue
            C['rowsCompared']+=1; sources.add(plane['id'])
            planeBox=ivdot([sub(cell(w),deg(o)) for w,o in zip(points,O)],list(map(deg,N)))
            status=[sign(rawResidual),strictSign(planeBox)]
            if status[0]==0:C['literalXYZExactlyOnPlane']+=1
            if status[1]:C['literalXYZCellExcludesPlane']+=1
            U,V=map(val,old)
            q0=cone_signs(P,c['carriers'][1-slot]['scalar'])
            diag[tuple(q0) if q0 is not None else ('refusedCone',)]+=1
            rawUV=list(map(deg,projection(W,X,Y)))
            projUV=list(map(deg,projection(W,XP,Y)))
            unitUV=[mul(deg(dot(W,x)),inv(nm)) for x,nm in zip([XP,Y],[xlen,ylen])]
            alternatives=[
               ('storedAffine',rawUV,[add(deg(o),deg(U*x+V*y)) for o,x,y in zip(O,X,Y)]),
               ('projectedAffine',projUV,[add(deg(o),deg(U*x+V*y)) for o,x,y in zip(O,XP,Y)]),
               ('projectedUnit',unitUV,[add(deg(o),add(mul(deg(U*x),inv(xlen)),mul(deg(V*y),inv(ylen)))) for o,x,y in zip(O,XP,Y)])]
            for name,uv,reconstruction in alternatives:
                match=[strict_or_excluded(x,y) for x,y in zip(uv,old)]
                out=[strict_or_excluded(x,y) for x,y in zip(reconstruction,points)]
                C[name+':'+':'.join(out)]+=1
                for j,iv in enumerate(uv):
                    if not coarse[j]:continue
                    controls[name+':own:'+match[j]]+=1
                    rev=strict_or_excluded((-iv[1],-iv[0]),old[j])
                    controls[name+':oppositeSign:'+rev]+=1
                    for l,sw in enumerate(vs[4*i:4*i+4]):
                        if l==2*slot+j or not regular(sw):continue
                        r0=strict_or_excluded(iv,sw)
                        controls[name+':wrongColumn:'+r0]+=1
                        if r0!='excluded':observations.append([*k,c['id'],slot,i,j,l,name,'wrongColumn',r0])
                    for shift in [-4,-2,2,4]:
                        dx=off-offset+8*j+shift
                        if not 0<=dx<=end-offset-8:continue
                        sw=c['data'][2][2*dx:2*(dx+8)]
                        if not regular(sw):continue
                        r0=strict_or_excluded(iv,sw)
                        controls[name+':displaced:'+r0]+=1
                        if r0!='excluded':observations.append([*k,c['id'],slot,i,j,shift,name,'displaced',r0])
                if all(z=='excluded' for z in match):continue
                wrong=[]
                for j,(v,w) in enumerate(zip(uv,old)):
                    if match[j]=='excluded' or not coarse[j]:continue
                    shift=[]
                    for d0 in [-4,-2,2,4]:
                        u0=off-offset+8*j+d0
                        if 0<=u0 and u0+8<=end-offset:
                            w1=c['data'][2][2*u0:2*u0+16]
                            shift.append([d0,strict_or_excluded(v,w1) if regular(w1) else 'notFinite'])
                    crossCols=[l for l,w1 in enumerate(vs[4*i:4*i+4]) if l!=2*slot+j and regular(w1) and strict_or_excluded(v,w1)!='excluded']
                    rev=strict_or_excluded((-v[1],-v[0]),w)
                    exactMatch=v[0]==v[1]==val(w)
                    wrong.append([j,match[j],exactMatch,shift,crossCols,rev])
                if not wrong:continue
                hit.append([*k,f['config'],f['code'],c['id'],plane['id'],slot,i,off,name,status,
                            [sign(xn),sign(U*xn)],q0,match,out,wrong])
                C['rowModelSurvival']+=1
    assert not records
    if C:source_summaries.append([*k,f['config'],f['code'],dict(C),len(sources)])

assert not prior
for row in source_summaries:ctr.update(row[5])
print(json.dumps({'counts':dict(ctr),'perFrame':source_summaries,'comparisons':hit,'testedSignConeResiduals':[[list(k),v] for k,v in sorted(diag.items(),key=lambda x:str(x[0]))],'controlCounts':controls,'falsePositionFits':observations},separators=(',',':'),sort_keys=True))
