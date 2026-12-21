"""Test plane-frame rounding cells without choosing a normalized frame."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from math import inf,isfinite,isqrt,nextafter
from pathlib import Path
import json,lzma,sys

p=Path(sys.argv[1])
s=(p/'EXP1840/check.py').read_text()
ns=dict(sys=sys)
exec(compile(s.split('now=json.load')[0],str(p/'EXP1840/check.py'),'exec'),ns)
grab,dot,cross=map(ns.get,('grab','dot','cross'))
pn=ns['ns']
src=(p/'EXP1802/check.py').read_text().split('new=json.load')[0]
guard="    if dot(A,A)!=1 or dot(X,X)!=1 or dot(A,X)!=0:return 'non-orthonormal plane frame',None\n"
assert src.count(guard)==1
alternate={'sys':sys}
exec(compile(src.replace(guard,''),str(p/'EXP1802/check.py'),'exec'),alternate)
cox=pn['cox']

def cell(q):
    f=float(q)
    assert Q(f)==q and isfinite(f)
    d,e=nextafter(f,-inf),nextafter(f,inf)
    assert isfinite(d) and isfinite(e)
    return (Q(d)+q)/2,(Q(e)+q)/2

def add(A,B):return A[0]+B[0],A[1]+B[1]
def sub(A,B):return A[0]-B[1],A[1]-B[0]
def mul(A,B):
    p=[u*v for u in A for v in B]
    return min(p),max(p)
def sq(A):
    a,b=A
    return (min(a*a,b*b) if a*b>0 else Q(0)),max(a*a,b*b)
def addall(As):
    A=list(As)
    return sum(x[0] for x in A),sum(x[1] for x in A)
def icross(A,B):
    return tuple(sub(mul(A[(i+1)%3],B[(i+2)%3]),mul(A[(i+2)%3],B[(i+1)%3])) for i in range(3))
def idot(A,B):
    return addall(mul(a,b) for a,b in zip(A,B,strict=True))
def interval_affine(params,origin,A,X):
    u,v=params
    return tuple(add(o,add(mul((u,u),x),mul((v,v),y))) for o,x,y in zip(origin,X,icross(A,X),strict=True))
def disjoint(A,B):
    return A[1]<B[0] or B[1]<A[0]
def margin(A,B):
    return max(Q(0),B[0]-A[1],A[0]-B[1])
def interval_gap(A,B):
    return max(margin(a,b) for a,b in zip(A,B,strict=True))

def unit_witness(A,X,abox,xbox):
    aa=dot(A,A)
    assert aa>0
    factor=dot(A,X)/aa
    perp=tuple(x-factor*a for a,x in zip(A,X,strict=True))
    assert dot(A,perp)==0
    xx=dot(perp,perp)
    assert xx>0
    scale=1<<220
    def inside(v,n,boxes):
        z=isqrt((n.numerator*scale*scale)//n.denominator)
        low,high=Q(z,scale),Q(z+1,scale)
        assert 0<low<=high and low*low<=n<high*high
        if low*low==n:
            high=low
        normal=[mul((x,x),(1/high,1/low)) for x in v]
        return all(l<=a<=b<=r for (l,r),(a,b) in zip(boxes,normal,strict=True))
    return inside(A,aa,abox) and inside(perp,xx,xbox)

def curve_uv(shape):
    periodic,rational=shape['flags']
    n=shape['n']; degree,dim,count,knots=n
    C=grab(shape['C']); K=grab(shape['K']); M=shape['M']
    assert not periodic and len(K)==len(M)==knots and dim==2+int(rational)
    k=tuple(k for v,c in zip(K,M,strict=True) for k in [v]*c)
    D=(k[degree],k[count])
    controls=[C[i:i+dim] if rational else C[i:i+dim]+(Q(1),) for i in range(0,len(C),dim)]
    assert len(controls)==count
    T=[grab(v)[0] for v in shape['p']]
    out=[]
    for x in T:
        l,ws=cox((degree,count,k,D,D),x)
        nums=[sum(w*C[j] for w,C in zip(ws,controls[l:l+len(ws)],strict=True)) for j in range(3)]
        assert nums[2]>0
        out.append(tuple(v/nums[2] for v in nums[:2]))
    return out

full=json.load(sys.stdin); keys={f['h'] for f in full}
old=[f for f in json.load(lzma.open(p/'EXP1795/proof-v.json.xz')) if f['h'] in keys]
prior=json.load(open(p/'EXP1840/proof.json'))
by_key={(row['file'],row['edge']):row for row in prior['rows']}
C=Counter(); evidence=[]
for q,r in zip(full,old,strict=True):
    for e in q['edges']:
        for f in e[3]:
            extra=f.pop()
            if not extra:
                continue
            shape=extra['shape']
            witness=next(s for s in by_key[q['h'],e[0]]['twoOwnedFinTraces'] if s['fin']==f[0])
            reason=pn['phase'](shape)[0]
            assert reason==witness.get('refused')
            if reason is None:
                C['exactFrameControls']+=1
            else:
                assert reason=='non-orthonormal plane frame'
                C['nonOrthogonalOrNonUnitFrames']+=1
            O,A,X=[grab(x) for x in shape['plane']]; Y=cross(A,X)
            unit=[dot(A,A)==1,dot(X,X)==1,dot(A,X)==0]
            o,a,x=[tuple(map(cell,row)) for row in (O,A,X)]
            tests=[addall(map(sq,a)),addall(map(sq,x)),idot(a,x)]
            failed=[not l<=goal<=h for (l,h),goal in zip(tests,(1,1,0),strict=True)]
            feasible=[unit_witness(A,X,a,x),unit_witness(X,A,x,a)]
            assert not any(failed) or not any(feasible)
            C['frameBoxInfeasible']+=any(failed)
            C['exactFrameWitness' if reason is None else 'refusedFrameBoxWitness']+=any(feasible)

            raw,actual=[tuple(map(grab,shape[k])) for k in ('xyz','fin')]
            U=curve_uv(shape)
            outcome,phase=alternate['phase'](shape)
            assert outcome is None
            checks=[]
            for k,(u,v) in enumerate(U):
                P=tuple(o0+u*x0+v*y0 for o0,x0,y0 in zip(O,X,Y,strict=True))
                H=interval_affine((u,v),o,a,x)
                assert all(l<=z<=h for (l,h),z in zip(H,P,strict=True))
                known=[raw[k],actual[k]]; cells=[list(map(cell,x)) for x in known]
                gaps=[interval_gap(H,Z) for Z in cells]
                assert [(g>0) for g in gaps]==[any(disjoint(a,b) for a,b in zip(H,Z,strict=True)) for Z in cells]
                prefix='control' if reason is None else 'refusedFrame'
                C[prefix+'AffineExactSavedTrim']+=P==raw[k]
                C[prefix+'AffineExactOwnedVertex']+=P==actual[k]
                C[prefix+'RoundingExcludesSavedTrim']+=gaps[0]>0
                C[prefix+'RoundingExcludesOwnedVertex']+=gaps[1]>0
                checks.append(dict(exactSavedTrim=P==raw[k],exactOwnedVertex=P==actual[k],
                    minimumLInfBoxGap24=[ns['bracket'](g*g) for g in gaps],outsideClosedBox=[g>0 for g in gaps]))
            assert [x['exactSavedTrim'] for x in checks]==phase['matchesTrim']
            assert [x['exactOwnedVertex'] for x in checks]==phase['matchesFIN']
            if reason is None:
                assert all(x['exactSavedTrim'] and not x['outsideClosedBox'][0] for x in checks)
            evidence.append(dict(file=q['h'],edge=e[0],fin=f[0],trim=f[2],plane=f[5],
                 reason=reason,exactNormAndDotTests=unit,closedBoxExcludesFrameContract=failed,analyticFrameWitness=feasible,endpoints=checks,
                 curveDigest=phase['literalGeometryWordsSHA256']))
    assert q==r
assert C['exactFrameControls']==14 and C['nonOrthogonalOrNonUnitFrames']==10
print(json.dumps(dict(counts=C,priorSHA256=ns['digest'](full),rows=evidence),sort_keys=True,separators=(',',':')))
