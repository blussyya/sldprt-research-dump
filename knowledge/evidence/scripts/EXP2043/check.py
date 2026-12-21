from collections import Counter
from fractions import Fraction as F
from functools import cache
from hashlib import sha256
from math import isfinite,inf,nextafter
from pathlib import Path
from struct import unpack,pack
import json,lzma,sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=65
S=Path(sys.argv[1]);mode=sys.argv[2]
assert mode in ('original','net')
def split(h):return tuple(h[i:i+16]for i in range(0,len(h),16))
@cache
def raw(w):return unpack('>d',bytes.fromhex(w))[0]
@cache
def q(w):return F(raw(w))
@cache
def valid(w):
    return w!=pack('>d',-3.14158e13).hex() and all(isfinite(x)for x in (raw(w),nextafter(raw(w),inf),nextafter(raw(w),-inf)))
@cache
def cell(w):
    x=raw(w);lo=(F(nextafter(x,-inf))+F(x))/2;hi=(F(nextafter(x,inf))+F(x))/2
    if x==0:return (lo,F(0))if w.startswith('8')else(F(0),hi)
    return lo,hi
def reverse(w):return f'{int(w[0],16)^8:x}'+w[1:]
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(a,b):return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]for i in range(3))
def outside(a,b):return a[1]<b[0]or b[1]<a[0]
def strict(a,b):return b[0]<a[0]<=a[1]<b[1]
def ivq(v):return iv.mpf(v.numerator)/v.denominator
def check_interval(fun,a,b):
    t=iv.mpf([ivq(a).a,ivq(b).b])
    return tuple(F(*to_rational(z))for z in fun(t)._mpi_)
@cache
def trig(a,b):
    return check_interval(iv.cos,a,b),check_interval(iv.sin,a,b)
def analytic(surface):
    if surface['type']!='CYLINDER':return None
    D=surface['scalar'];assert all(k in D for k in ('pvec','axis','x_axis','radius'))
    O,A,X=[tuple(map(q,split(D[k][2])))for k in ('pvec','axis','x_axis')]
    Y=cross(A,X);R=q(D['radius'][2])
    if not dot(A,A)==dot(X,X)==dot(Y,Y)==1 or dot(A,X)!=0 or R<=0:return None
    assert all(sum(x!=0 for x in s)==1 and all(x in (0,1,-1)for x in s)for s in (A,X,Y))
    return O,A,X,Y,R
def transformed(frame,xyz):
    O,A,X,Y,R=frame
    B=[]
    for D in (X,Y,A):
        k=next(j for j,x in enumerate(D)if x)
        u,v=sorted((a-O[k])*D[k] for a in cell(xyz[k]))
        B.append((u/R,v/R)if D!=A else(u,v))
    return B
def ss(a,b):
    return (0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b))
def radial(B):
    r=[ss(*z)for z in B[:2]]
    return sum(v[0]for v in r)<=1<=sum(v[1]for v in r)
def status(B,words,depth=8):
    if not all(valid(w) for w in words)or abs(q(words[0]))>10000:return 'illConditioned'
    u,v=map(cell,words)
    if outside(v,B[2]):return 'axialExcluded'
    if not radial(B):return 'radialExcluded'
    axis=max(v[0],B[2][0])<min(v[1],B[2][1])
    stack=[(u[0],u[1],0)]; unknown=False
    while stack:
        a,b,d=stack.pop()
        enc=trig(a,b)
        if any(outside(x,y)for x,y in zip(enc,B[:2],strict=True)):continue
        m=(a+b)/2
        if axis and u[0]<m<u[1] and all(strict(x,y)for x,y in zip(trig(m,m),B[:2],strict=True)):
            return 'strict'
        if d==depth or a==b:
            unknown=True
        else:stack.extend(((a,m,d+1),(m,b,d+1)))
    return 'inconclusive' if unknown else 'angularExcluded'
def convert_net(f):
    out=[]
    for c,d in zip(f['C'],f['data'],strict=True):
        a=c['chart']['position']; b=d['values']
        out.append(dict(id=c['index'],chartId=c['chart']['index'],dataId=d['index'],
          support=[[s['index'],s['kind']]for s in c['surfaces']],kind=d['type'],count=c['chart']['n'],unique=c['unique'],
          carriers=[dict(id=s['index'],type=s['kind'],scalar={k:[v['at'],v['end'],v['word']]for k,v in s['raw'].items()})for s in c['surfaces']],
          data=[b['at'],b['end'],b['word']],chart=[a['at'],a['end'],a['word']]))
    return out
prior={}
residual={}
if mode=='original':
    base=lzma.decompress((S/'EXP2029/residual.ndjson.xz').read_bytes())
    assert sha256(base).hexdigest()==json.load(open(S/'EXP2029/counts.json'))['residualSHA256']
    residual={(h,s,f):{p for a,b,k,_ in rr if k=='INTERSECTION_DATA.values' for p in range(a,b)}for h,s,f,rr in map(json.loads,base.splitlines())}
    prior={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(S/'EXP1689/proof.json.xz'))['frames']}
C=Counter(); results=[]
for f in json.load(sys.stdin):
    key=tuple(f[k]for k in ('h','stream','frame'))
    curves=f['curves'] if mode=='original' else convert_net(f)
    if mode=='original':
        p=prior.pop(key); assert (f['streamDigest'],f['expandedDigest'])==(p['streamDigest'],p['expandedDigest'])
        old={r['curve']:r for r in p['records']}
    for c in curves:
        if mode=='original':
            d=old.pop(c['id'])
            assert [d['chart'],d['data'],d['uvType'],d['sampleCount'],d['surfaceOrder'],d['dataRange'],d['positionRange']]==[
                c['chartId'],c['dataId'],c['kind'],c['count'],c['support'],c['data'][:2],c['chart'][:2]]
        if c['kind']!=4 or not c['unique']:continue
        C['uniqueCode4Records']+=1
        n=c['count']; a,z,words=c['data'];x,y,hvec=c['chart']
        if z-a!=32*n or y-x!=24*n:
            C['outsideExactFourWordNoExtra']+=1;continue
        if not any(s['type']=='CYLINDER'for s in c['carriers']):continue
        C['code4CarrierRecords']+=1
        supports=[analytic(s)for s in c['carriers']]
        if not any(supports):
            C['cylinderWithoutExactUnitFrame']+=1;continue
        dp=split(words); xp=split(hvec)
        for j,frame in enumerate(supports):
            if frame is None:continue
            out=[];C['unitSupportUses']+=1
            for k in range(n):
                w=dp[4*k+2*j:4*k+2*j+2];p=xp[3*k:3*k+3]
                if not all(valid(y)for y in (*w,*p)):
                    C['unsupportedNonfiniteNullRows']+=1;continue
                bbox=transformed(frame,p)
                off=a+32*k+16*j
                occ=[all(t in residual[key]for t in range(off+o,off+o+8))for o in (0,8)]if mode=='original'else []
                sc='coarse'+str(sum(occ))if mode=='original'else 'net'
                typ=status(bbox,w)
                C[sc+':'+typ]+=1
                if typ!='strict':
                    out.append([k,off,occ,typ,{}]);continue
                controls={'swap':status(bbox,(w[1],w[0])),
                 'oppositeU':status(bbox,(reverse(w[0]),w[1])),
                 'oppositeV':status(bbox,(w[0],reverse(w[1]))),
                 'wrongSlot':status(bbox,dp[4*k+2*(1-j):4*k+2*(1-j)+2])}
                def neg(bb):return (-bb[1],-bb[0])
                controls['basisReversed']=status([neg(bbox[0]),neg(bbox[1]),bbox[2]],w)
                controls['basisQuarterTurn']=status([bbox[1],neg(bbox[0]),bbox[2]],w)
                controls['basisOtherQuarterTurn']=status([neg(bbox[1]),bbox[0],bbox[2]],w)
                affine=[tuple(x/frame[-1]for x in cell(v))for v in w]
                controls['cartesianAffinePair']='excluded' if any(outside(x,y)for x,y in zip(affine,bbox[:2],strict=True))else 'overlap'
                for d in (-4,-2,2,4):
                    at=off-a+d
                    if 0<=at<=len(words)//2-16:
                        controls['shift'+str(d)]=status(bbox,(words[2*at:2*at+16],words[2*at+16:2*at+32]))
                if supports[1-j] and supports[1-j]!=frame:
                    controls['wrongSupport']=status(transformed(supports[1-j],p),w)
                for g,v in controls.items():C[g+':'+v]+=1
                out.append([k,off,occ,typ,controls])
            results.append(dict(h=f['h'],code=f['code'],config=f['config'],stream=f['stream'],frame=f['frame'],
                streamDigest=f['streamDigest'],expandedDigest=f['expandedDigest'],owner=c['id'],chart=c['chartId'],companion=c['dataId'],
                range=[a,z],supports=c['support'],slot=j,rows=out))
    if mode=='original':assert not old
assert not prior
print(json.dumps(dict(mode=mode,counts=C,records=results),sort_keys=True,separators=(',',':')))
