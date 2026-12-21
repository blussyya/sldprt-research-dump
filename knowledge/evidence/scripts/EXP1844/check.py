from fractions import Fraction as Q
from itertools import pairwise,product
from math import isfinite,factorial
from struct import unpack
from collections import Counter
import json,lzma,sys

def words(w):
    b=bytes.fromhex(w[2])
    assert len(b)==w[1]-w[0] and len(b)%8==0
    v=unpack('>'+('d'*(len(b)//8)),b)
    assert all(isfinite(x) and x!=-3.14158e13 for x in v)
    return tuple(map(Q,v))
def basis(K,p,k,x):
    B=[Q(i==k) for i in range(len(K)-1)]
    for j in range(1,p+1):
        B=[((x-K[i])*B[i]/(K[i+j]-K[i]) if K[i+j]>K[i] else Q(0))+
           ((K[i+j+1]-x)*B[i+1]/(K[i+j+1]-K[i+1]) if K[i+j+1]>K[i+1] else Q(0)) for i in range(len(B)-1)]
    assert sum(B)==1 and all(z>=0 for z in B)
    return B
def mm(A,B):return min(A[0],B[0]),max(A[1],B[1])
def pow2(x):
    if not x:return None
    q=abs(x);k=q.numerator.bit_length()-q.denominator.bit_length()
    k-=q<Q(2)**k
    assert Q(2)**k<=q<Q(2)**(k+1)
    return k
def sg(x):return (x>0)-(x<0)

def classify(UV):
    if UV is None:return None,{'refusal':'untyped UV basis'}
    p,d,n,nk=UV['shape'];per,rat=UV['flags'];meta={'degree':p,'rational':rat,'periodic':per,'senses':UV['senses']}
    T=[words(q)[0] for q in UV['params']]; lo,hi=sorted(T)
    meta['parameterOrder']=sg(T[1]-T[0])
    meta['spSensePredictsOrder']=meta['parameterOrder']==(1 if UV['senses'][1]=='+' else -1)
    meta['negatedSpSensePredictsOrder']=meta['parameterOrder']==(-1 if UV['senses'][1]=='+' else 1)
    meta['uvSensePredictsOrder']=meta['parameterOrder']==(1 if UV['senses'][2]=='+' else -1)
    if per:return None,{**meta,'refusal':'periodic UV basis outside scope'}
    if d!=2+rat or not 0<p<n<=512:return None,{**meta,'refusal':'unsupported UV shape'}
    k0=words(UV['knots']);m=UV['mult'];a=words(UV['controls'])
    if len(k0)!=len(m) or not 2<=nk<=len(k0) or len(a)!=d*n:
        return None,{**meta,'refusal':'unsupported raw array extent'}
    if any(t!=0 for t in m[nk:]) or any(k!=0 for k in k0[nk:]):
        return None,{**meta,'refusal':'nonpadding knot tail'}
    if any(not 0<v<=p+1 for v in m[:nk]) or any(x>=y for x,y in pairwise(k0[:nk])):
        return None,{**meta,'refusal':'unsupported knot ordering'}
    K=[v for v,j in zip(k0[:nk],m[:nk]) for _ in range(j)]
    if len(K)!=n+p+1 or K[p]>=K[n]:return None,{**meta,'refusal':'incomplete canonical basis'}
    pts=[a[i:i+d]+(() if rat else (Q(1),)) for i in range(0,len(a),d)]
    if not all(z[2]>0 for z in pts):return None,{**meta,'refusal':'nonpositive weight'}
    if not K[p]<=lo<hi<=K[n]:return None,{**meta,'refusal':'unwrapped trim outside literal basis'}
    cells=[(k,max(lo,K[k]),min(hi,K[k+1])) for k in range(p,n) if max(lo,K[k])<min(hi,K[k+1])]
    assert cells[0][1]==lo and cells[-1][2]==hi and all(y[1]==x[2] for x,y in pairwise(cells))
    def H(k,t):
        w=basis(K,p,k,t)
        return tuple(sum(b*q for b,q in zip(w,a)) for a in zip(*pts))
    def eval(k,t):
        h=H(k,t); assert h[2]>0
        return (h[0]/h[2],h[1]/h[2])
    ends=[(eval(k,x),eval(k,y)) for k,x,y in cells]
    continuous=all(x[1]==y[0] for x,y in pairwise(ends))
    P=[ends[0][0],ends[-1][1]]
    if T[1]<T[0]:P.reverse()
    reference=eval(cells[0][0],sum(cells[0][1:])/2)
    bad=[None,None]
    for k,x,y in cells:
        for j in range(1,p+2):
            t=x+(y-x)*Q(j,p+2)
            z=eval(k,t)
            for ax in (0,1):
                if bad[ax] is None and z[ax]!=reference[ax]:
                    bad[ax]=[k,j,pow2(z[ax]-reference[ax])]
    const=[x is None for x in bad]
    meta.update({'cells':len(cells),'continuousLiteralUV':continuous,'constantUV':const,
                 'counterexampleOrdinalsAndSeparationExponents':bad,'endpointDirection':list(map(sg,(P[1][0]-P[0][0],P[1][1]-P[0][1])))})
    # A polynomial linear UV has no interior overshoot on a single cell. A
    # rational linear UV with positive weights has the same monotonic property.
    # For higher degree require a separate monotonicity check; do not guess.
    if not continuous:return P,{**meta,'finiteCut':'literal cell join disagreement'}
    if sum(const)!=1:return P,{**meta,'finiteCut':'requires exactly one constant coordinate'}
    free=const.index(False)
    z=[a[0][free] for a in ends]+[ends[-1][1][free]]
    if p!=1 or z[-1]==z[0] or not all(sg(z[-1]-z[0])*(b-a)>=0 for a,b in pairwise(z)):
        return P,{**meta,'finiteCut':'unproved free-axis monotonic range'}
    return P,{**meta,'finiteCut':'axial line segment' if const[0] else 'angular circular cut'}

def add(A,B):return A[0]+B[0],A[1]+B[1]
def mul(A,b):return min(a*b for a in A),max(a*b for a in A)
def trig(u):
    # Taylor with a bounded derivative; no floating reduction or pi estimate.
    assert abs(u)<=16
    n=127
    sin=sum((-1)**i*u**(2*i+1)/factorial(2*i+1) for i in range(64))
    cos=sum((-1)**i*u**(2*i)/factorial(2*i) for i in range(64))
    err=abs(u)**(n+1)/factorial(n+1)
    assert err<Q(2)**-192
    return (cos-err,cos+err),(sin-err,sin+err)
def point_boxes(u,v,O,A,X,Y,R):
    co,si=trig(u)
    return [add((o+v*a,o+v*a),add(mul(co,R*x),mul(si,R*y))) for o,a,x,y in zip(O,A,X,Y)]
def box_dist2(B,C):
    ds=[(l-p,h-p) for (l,h),p in zip(B,C)]
    return sum(min(l*l,h*h) if l*h>0 else 0 for l,h in ds),sum(max(l*l,h*h) for l,h in ds)
def norm_bands(d):
    return [pow2(d[0])//2 if d[0]>0 else None,(pow2(d[1])//2)+1 if d[1]>0 else None]
def atan_bracket(x):
    assert 0<x<1
    t=sum((-1)**j*x**(2*j+1)/(2*j+1) for j in range(64))
    a,b=t,t+x**129/129
    assert a<b
    return a,b

def pi_bracket():
    a,b=atan_bracket(Q(1,5));c,d=atan_bracket(Q(1,239))
    low,high=16*a-4*d,16*b-4*c
    assert 3<low<high<4
    return low,high

def cut(P,meta,x):
    if P is None:return
    if not all(abs(p[0])<=16 for p in P):
        meta['analyticEndpointCheck']='longitude outside exact Taylor scope'
        return
    O,A,X,R=[words(q) for q in x['host']];r,=R
    Y=tuple(A[(i+1)%3]*X[(i+2)%3]-A[(i+2)%3]*X[(i+1)%3] for i in range(3))
    assert all(sum(z*z for z in v)==1 for v in (A,X,Y))
    xyz=[words(q) for q in x['xyz']]
    fin=[words(q) if q else None for q in x['fin']]
    normal=[point_boxes(u,v,O,A,X,Y,r) for u,v in P]
    controls=[[(u,-v) for u,v in P],[(-u,v) for u,v in P],list(reversed(P))]
    ctl=[]
    D=[box_dist2(q,p) for p,q in zip(xyz,normal)]
    for zz in controls:
        M=[box_dist2(point_boxes(u,v,O,A,X,Y,r),p) for (u,v),p in zip(zz,xyz)]
        ctl.append([a[1]<b[0] for a,b in zip(D,M)])
    swapped=None
    if all(abs(p[1])<=16 for p in P):
        sw=[box_dist2(point_boxes(v,u,O,A,X,Y,r),p) for (u,v),p in zip(P,xyz)]
        swapped=[a[1]<b[0] for a,b in zip(D,sw)]
    meta.update({'savedTrimDistanceBands':list(map(norm_bands,D)),
                 'signedAndReverseControlsNearestDirect':ctl,'swappedUVControlNearestDirect':swapped,
                 'orderedFINDistanceBands':[norm_bands(box_dist2(q,p)) if p is not None else None for p,q in zip(fin,normal)]})
    if meta.get('finiteCut')=='axial line segment':
        assert P[0][0]==P[1][0]
        meta['constantLongitudeNonzero']=P[0][0]!=0
    meta['savedTrimEndpointStatus']=['strict nonzero' if a>0 else 'exact zero' if b==0 else 'enclosure overlaps' for a,b in D]
    if meta.get('finiteCut')=='angular circular cut':
        w=abs(P[1][0]-P[0][0]);lo,hi=pi_bracket()
        assert w>0
        meta['absoluteAngularWidthVsTurn']='below' if w<2*lo else 'above' if w>2*hi else 'unresolved'
        if w<2*lo:
            meta['turnDeficitBand']=[pow2(2*lo-w),pow2(2*hi-w)+1]
        if w>2*hi:
            meta['turnExcessBand']=[pow2(w-2*hi),pow2(w-2*lo)+1]
            meta['finiteCut']='overturn trace, not a simple circular cut'

prior=json.load(open(sys.argv[2]))['rows']; keyed={(x[0],x[3],x[4]):x for x in prior}
baseline={r['h']:r for r in json.load(lzma.open(sys.argv[1])) if r['h'] in {z[0] for z in prior}}
out=[]
for f in json.load(sys.stdin):
    h=f['h']
    for e,b,_,trims in f['edges']:
        for t in trims:
            x=t.pop()
            if not x:continue
            z=keyed.pop((h,e,t[0]))
            assert z[:7]==[h,f['code'],f['expandedDigest'],e,t[0],t[2],t[5]] and z[7] and t[6]=='CYLINDER'
            P,meta=classify(x['uv'])
            cut(P,meta,x)
            out.append([*z[:7],meta])
    assert baseline.pop(h)==f
assert len(out)==19 and not keyed and not baseline
print(json.dumps(out,separators=(',',':')))
