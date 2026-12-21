"""Compare the declared chart cone and actual incident FACE cone."""
from collections import Counter
from pathlib import Path
import json
import sys
import struct

S=Path(sys.argv[1])
p=S/'EXP2118/check.py'
src=p.read_text()
exec(compile(src[:src.index('wanted={}')],str(p),'exec'),globals())

def cone(fields):
    p=words(fields['pvec']);a=words(fields['axis']);r,=words(fields['radius'])
    c,=words(fields['cos_half_angle']);s,=words(fields['sin_half_angle'])
    [k]=[j for j,q in enumerate(a) if q]
    assert abs(a[k])==1 and r>0 and c>0
    return (p,a,r,c,s,k)

def base_bin(x):
    assert x>0
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<F(2)**e:e-=1
    assert F(2)**e<=x<F(2)**(e+1)
    return e

f,=json.load(sys.stdin)
C=Counter();out=[]
for s in f['rows']:
    old,new=cone(s['cone']),cone(s['actualCone'])
    p,A,r,c,t,k=old; p1,A1,r1,c1,t1,k1=new
    assert (p,A,k)==(p1,A1,k1) and r1!=r
    delta=abs(r-r1); radiusBin=base_bin(delta)
    x,y=t/c,t1/c1
    h=None if x==y else (r1-r)/(x-y)
    if h is not None:assert r+h*x==r1+h*y
    ring=h is not None and r+h*x>0
    C['edges']+=1
    C['positiveCommonRing']+=ring
    if ring:
        centre=tuple(z+h*a for z,a in zip(p,A,strict=True))
        commonRadius=r+h*x
        for j in range(3):
            if j==k:continue
            for sign in (-1,1):
                q=tuple(a+(sign*commonRadius if i==j else 0) for i,a in enumerate(centre))
                for C0 in (old,new):
                    zero,branch=eval_cone(C0,q)
                    assert zero==0 and branch>0
                C['independentCommonRingPoints']+=1
    def axial(q):return dot(tuple(z-o for z,o in zip(q,p,strict=True)),A)
    def on(g,q):
        residual,branch=eval_cone(g,q)
        return residual==0 and branch>=0
    X=bytes.fromhex(s['xyz'][2]);H=bytes.fromhex(s['data'][2]);B=surface(s)
    detail=[]; gap=[]
    for j,(u,p0) in enumerate(zip(struct.iter_unpack('>4d',H),struct.iter_unpack('>3d',X),strict=True)):
        u,v=map(dec,u[2:]);q=tuple(map(dec,p0))
        b=tuple(cell(w,bool(X[24*j+8*i]&128))for i,w in enumerate(p0))
        p0A,p1A=choose(*b[k],A[k])
        h0,h1=p0A-p[k]*A[k],p1A-p[k]*A[k]
        missesCommon=not ring or not h0<=h<=h1
        if missesCommon and ring:
            gap.append(base_bin(min(abs(h-h0),abs(h-h1))))
        old0,new0=on(old,q),on(new,q)
        oldB,newB=exclude_box(old,b),exclude_box(new,b)
        val=eval3(B,(u,v),True)
        dual=None if val is None else [on(old,val),on(new,val)]
        C['rows']+=1
        for key,b1 in [('literalDeclared',old0),('literalActual',new0),('savedBoxDeclaredRefusal',oldB),
                       ('savedBoxActualRefusal',newB),('commonRingOutsideSavedXYZBoxAxial',missesCommon),
                       ('splineCentreAdmitted',val is not None),('splineCentreOnActualCone',dual is not None and dual[1])]:
            C[key]+=b1
        detail.append([j,old0,new0,oldB,newB,missesCommon,dual])
    points=[]
    for q in s['points']:
        x=words(q['at'])
        old0,new0=on(old,x),on(new,x)
        C['finUses']+=1
        C['finPointOnDeclaredCone']+=old0
        C['finPointOnActualCone']+=new0
        C['finPointAtCommonRingHeight']+=ring and h==axial(x)
        points.append([q['fin'],q['point'],q['surface'],old0,new0])
    out.append(dict(curve=s['curve'],edge=s['edge'],declaredCone=s['support'][0][0],
                    actualCone=next(z['surface'][0] for z in s['points'] if z['surface'][1]=='CONE'),
                    surface=s['support'][1][0],radiusDifferenceBinMetres=radiusBin,hasPositiveCommonRing=ring,
                    axialGapBinMetres=[min(gap),max(gap)] if gap else None,
                    samples=detail,points=points))
assert C['edges']==4 and C['rows']==56 and C['finUses']==8
print(json.dumps(dict(source=[f['h'],f['stream'],f['frame'],f['expandedDigest']],
                      counts=C,records=out),sort_keys=True,separators=(',',':')))
