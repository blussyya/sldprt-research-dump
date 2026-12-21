"""Compare the archived cone/spline source words as exact rationals."""
from bisect import bisect_right
from collections import Counter
from fractions import Fraction as F
from functools import cache
from math import inf,isfinite,nextafter
from pathlib import Path
import json
import lzma
import struct
import sys

S=Path(sys.argv[1])
ctx={}
file=S/'EXP2049/check-cells.py'
exec(compile(file.read_text().split('items=json.load(sys.stdin)',1)[0],str(file),'exec'),ctx)
deboor=ctx['deboor'];basis=ctx['bs_basis']
p=S/'EXP2079/exact.py';s=p.read_text()
exec(compile(s[s.index('def unpack_binary('):s.index('out=[]')],str(p),'exec'),globals())

def sq(a,b):
    return 0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b)
def choose(a,b,t):
    lo,hi=sorted((a*t,b*t))
    return lo,hi
def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))
def eval_cone(C,v):
    O,N,r,c,s,k=C
    q=tuple(x-t for x,t in zip(v,O,strict=True))
    h=dot(q,N)
    a=r*c+h*s
    res=c*c*(dot(q,q)-h*h)-a*a
    return res,a
def exclude_box(C,box):
    O,N,r,c,s,k=C
    B=[(a-t,b-t) for (a,b),t in zip(box,O,strict=True)]
    P=[sq(*B[i]) for i in range(3) if i!=k]
    r0,r1=map(sum,zip(*P,strict=True))
    alo,ahi=choose(*B[k],N[k]*s)
    lo,hi=sq(r*c+alo,r*c+ahi)
    return r*c+ahi<0 or c*c*r0>hi or c*c*r1<lo

def spline_box(B,uv,uvbox,at):
    A=B[0]
    ix=[min(n-1,max(d,bisect_right(K,x)-1))for (K,d,n,*_),x in zip(A,uv,strict=True)]
    if not all(len(O)==len(E)==2 and max(K[i],O[0],E[0])<=a<=b<=min(K[i+1],O[1],E[1])
               for (K,d,n,O,E),i,(a,b) in zip(A,ix,uvbox,strict=True)):
        return None
    widths=[max(q-a,b-q) for (a,b),q in zip(uvbox,uv,strict=True)]
    D=slope_bounds((tuple(A),B[1]),*ix)
    error=[sum(t[i]*w for t,w in zip(D,widths,strict=True)) for i in range(3)]
    return [(q-e,q+e) for q,e in zip(at,error,strict=True)]

def choose_fixed_v(C,B,uv,uvbox,xyzbox):
    K,d,n,O,E=B[0][0]
    u,v=uv;a,b=uvbox[0]
    i=min(n-1,max(d,bisect_right(K,u)-1))
    if not max(K[i],O[0],E[0])<=a<=b<=min(K[i+1],O[1],E[1]):
        return 'uBoxCrossesBasisOrDomain'
    assert d==1
    s,t=(eval3(B,(x,v),True)for x in (a,b))
    if s is None or t is None:return 'fixedVOutside'
    O,N,r,c,w,k=C
    A,Z=tuple(tuple(x-y for x,y in zip(p,O,strict=True)) for p in (s,t))
    q0,h0=eval_cone(C,s);q2,h2=eval_cone(C,t)
    q1=c*c*sum(A[j]*Z[j] for j in range(3) if j!=k)-h0*h2
    if max(h0,h2)<0:return 'wrongConeBranch'
    if min(q0,q1,q2)>0 or max(q0,q1,q2)<0:return 'strictFullFixedUCellMiss'
    if min(h0,h2)>0 and q0*q2<0:
        if all(a<x<b and a<y<b for x,y,(a,b) in zip(s,t,xyzbox,strict=True)):
            return 'jointStrictUVAndXYZBox'
        return 'fixedVRootButXYZUnverified'
    return 'unresolved'

wanted={}
for h,i,f,d,rows in json.loads(lzma.open(S/'EXP2101/proof.json.xz').read())['scope']:
    for a,b,z,s,m,v,c,n in rows:
        if z==4 and s==['CONE','B_SURFACE']:
            wanted.setdefault((h,i,f),{}).setdefault(m,[]).append((a,b,v,c,n,d))
f,=json.load(sys.stdin)
key=(f['h'],f['stream'],f['frame'])
W=wanted.pop(key); assert not wanted and len(W)==4
counts=Counter(); out=[]
for r in f['rows']:
    E=W.pop(r['curve']);base=r['data'][0]
    assert len(E)==r['count'] and all((v,c,n,d)==(r['id'],r['chart'],r['count'],f['expandedDigest']) for a,b,v,c,n,d in E)
    assert [(a,b) for a,b,*_ in E]==[(base+32*j+16,base+32*j+32) for j in range(r['count'])]
    C0=r['cone']; n=words(C0['axis']); o=words(C0['pvec'])
    [k]=[j for j,q in enumerate(n) if q]
    rad,=words(C0['radius']);c,=words(C0['cos_half_angle']);s,=words(C0['sin_half_angle'])
    assert abs(n[k])==1 and c>0 and rad>=0
    C=(o,n,rad,c,s,k); B=surface(r)
    sample=[]; rcount=Counter()
    H=bytes.fromhex(r['data'][2]); X=bytes.fromhex(r['xyz'][2])
    for j,(i,flag,raw) in enumerate(r['limits']):
        if flag=='L':
            lo=(0 if not j else r['count']-1)*24
            b=bytes.fromhex(raw[2])
            counts['orderedLiteralLimitEqualsXYZ']+=b==X[lo:lo+24]
        counts['typedLimits']+=1
    for j,(d,q) in enumerate(zip(struct.iter_unpack('>4d',H),struct.iter_unpack('>3d',X),strict=True)):
        uv=tuple(map(dec,d[2:])); xyz=tuple(map(dec,q)); cone,branch=eval_cone(C,xyz)
        xBox=tuple(cell(w,bool(X[24*j+8*i]&128)) for i,w in enumerate(q))
        uBox=tuple(cell(w,bool(H[32*j+16+8*i]&128)) for i,w in enumerate(d[2:]))
        e=eval3(B,uv,True)
        v=result(e,xyz,xBox)
        if v=='centralValueMiss' and excluded(B,uv,uBox,xBox,e):v='strictSplineWholeUVBoxMiss'
        cbox=exclude_box(C,xBox)
        meridian=choose_fixed_v(C,B,uv,uBox,xBox)
        flags=[v,'literalCone' if cone==0 and branch>=0 else 'literalConeMiss',
               'strictXYZBoxConeMiss' if cbox else 'XYZBoxConeUnresolved',meridian]
        if e is not None:
            rr,br=eval_cone(C,e)
            flags.append('splineCentresOnCone' if rr==0 and br>=0 else 'splineCentresOffCone')
            sb=spline_box(B,uv,uBox,e)
            if sb is not None:
                strict=exclude_box(C,sb)
                flags.append('strictConeMissOverFullSplineUVBox' if strict else 'coneUnresolvedOverFullSplineUVBox')
                if v=='strictSplineWholeUVBoxMiss':
                    assert any(h<a or b<l for (l,h),(a,b) in zip(sb,xBox,strict=True))
            else:flags.append('splineBoxCrossesBasisOrInterval')
        for q0 in flags:counts[q0]+=1;rcount[q0]+=1
        if cbox or v=='strictSplineWholeUVBoxMiss':counts['necessaryBoxConflict']+=1
        sample.append([j,base+32*j+16,flags])
    out.append([r['curve'],r['id'],r['chart'],r['support'],r['coneOwner'],r['coneFacePeers'],rcount,sample])
assert not W
print(json.dumps(dict(key=key,frameHash=f['expandedDigest'],counts=counts,records=out),sort_keys=True,separators=(',',':')))
