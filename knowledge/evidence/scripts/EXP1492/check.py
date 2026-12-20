"""Check literal spine supports on exact recorded binary64 values."""
from fractions import Fraction as F
import hashlib
import json
from math import isqrt, nextafter, sqrt
from pathlib import Path
import sys

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3]for j in range(3)]
def raw(a):return list(map(F,a))
def square(a):return dot(a,a)
def sgn(x):return (x>0)-(x<0)

def sqrt_bounds(x):
    s=2**256
    m=isqrt((x.numerator*s*s)//x.denominator)
    return F(m,s),F(m+1,s)

def outward(x,up):
    return nextafter(float(x),float('inf') if up else float('-inf'))

def check(r):
    idx,ty,base=r['other'];radius=F(r['expected'])
    n=raw(base['axis']);nn=square(n)
    out=[]
    for j,v in enumerate(r['operands']):
        d=v['data']
        if v['type']=='OFFSET_SURF' and d['basis']==idx:
            offset=F(d['d'])*(-1 if base['sense']=='-' else 1)
            err=offset-radius
            out.append(dict(slot=j,type='direct offset',exact=err==0,shiftErrorMetres=outward(abs(err),True),oppositeShiftErrorLowerMetres=outward(abs(offset+radius),False)))
            continue
        if v['type']!=ty:continue
        w=raw(d['axis']);ww=square(w);a=sub(raw(d['point']),raw(base['point']))
        cp=square(cross(n,w))
        directionError=sqrt(float(cp/(nn*ww)))
        if ty=='PLANE':
            k=dot(a,n)
            exactShift=sgn(k)==sgn(radius)and k*k==radius*radius*nn
            n0,n1=sqrt_bounds(nn)
            lo,hi=sorted([k/n0,k/n1])
            residual=outward(max(abs(lo-radius),abs(hi-radius)),True)
            opp0,opp1=lo+radius,hi+radius
            control=0 if opp0<=0<=opp1 else outward(min(abs(opp0),abs(opp1)),False)
            out.append(dict(slot=j,type='parallel plane',exact=cp==0 and exactShift,parallelExact=cp==0,
                shiftExact=exactShift,directionSine=directionError,shiftErrorMetres=residual,oppositeShiftErrorLowerMetres=control,normalSense=sgn(dot(n,w))))
        elif ty=='CYLINDER':
            line=square(cross(a,n))
            err=F(d['radius'])-F(base['radius'])-radius
            out.append(dict(slot=j,type='coaxial cylinder',exact=cp==0 and line==0 and err==0,
                parallelExact=cp==0,lineExact=line==0,shiftExact=err==0,directionSine=directionError,
                axisDistanceMetres=sqrt(float(line/nn)),shiftErrorMetres=outward(abs(err),True),oppositeShiftErrorLowerMetres=outward(abs(err+2*radius),False),normalSense=sgn(dot(n,w))))
    witnesses=[v for v in out if v.get('directionSine',0)<=1e-12 and v.get('axisDistanceMetres',0)<=1e-12 and v['shiftErrorMetres']<=1e-12]
    exact=[v for v in witnesses if v['exact']]
    return {**{k:r[k]for k in ('h','edge','curve','code','group','pair','spine','wrappers','otherOperand','selector')},
        'witnesses':witnesses,'literalCandidates':out,'exact':len(exact),
        'rawDigest':hashlib.sha256(json.dumps([r['other'],r['operands'],r['expected']],separators=(',',':')).encode()).hexdigest()}
for l in Path(sys.argv[1]).open():
    r=json.loads(l)
    print(json.dumps(check(r),separators=(',',':')))
