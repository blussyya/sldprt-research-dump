from fractions import Fraction as Q
import json
from pathlib import Path
import sys

source=Path(sys.argv[1]).read_text()
body,mark,_=source.partition('\nprior=')
assert mark
ns={}
exec(compile(body,sys.argv[1],'exec'),ns)
num=ns['num']


def read(xs):
    return tuple(num(bytes.fromhex(x)) for x in xs)


def sign(x):
    return (x>0)-(x<0)


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def difference(x,o):
    return tuple(a-b for a,b in zip(x,o,strict=True))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def lower_power(x):
    t=abs(x)
    e=t.numerator.bit_length()-t.denominator.bit_length()
    p=e-(t<Q(2)**e)
    assert Q(2)**p<=t<Q(2)**(p+1)
    return p


out=[]
for d in json.load(sys.stdin):
    error,s=ns['make_shape'](d['shape'])
    if error:
        out.append({'status':error})
        continue
    para=read(d['uv'])
    P=ns['evaluate'](s,*para)
    if P is None:
        out.append({'status':'outsideOrNullLiteralSplineDomain'})
        continue
    assert P==ns['evaluate'](s,*para,alternate=True)==ns['direct_homogeneous'](s,*para)
    xyz=read(d['xyz'])
    O,N,X=map(lambda k:read(d[k]),('origin','normal','x_axis'))
    assert any(N) and all(x is not None for x in xyz)
    Y=cross(N,X)
    unit=(dot(N,N)==dot(X,X)==dot(Y,Y)==1 and dot(N,X)==0)
    signed=dot(difference(P,O),N)
    QP=None
    if unit:
        plane_uv=read(d['planeUV'])
        if all(x is not None for x in plane_uv):
            u,v=plane_uv
            QP=tuple(o+u*x+v*y for o,x,y in zip(O,X,Y,strict=True))
            assert dot(difference(QP,O),N)==0
    savedRounded=all(ns['rounding_cell'](x,bytes.fromhex(b)) for x,b in zip(P,d['xyz']))
    ruleExact=QP==P
    exactChart=xyz==P
    exactPlaneChart=QP==xyz
    assert exactPlaneChart==d['publishedExactPlaneReconstruction']
    actualFIN=[i for i,r in enumerate(d['fin']) if r and P==read(r)]
    typedLimits=[(i,j) for i,x in enumerate(d['limit']) for j,r in enumerate(x) if P==read(r)]
    ax,a=s
    boundaryAxes=[(i,j) for i,axis in enumerate(ax) for j,t in enumerate([axis[2][axis[0]],axis[2][axis[1]]]) if para[i]==t]
    row={'status':'tested','sign':sign(signed),'absoluteNormalDotBinLowerPow2':lower_power(signed) if signed else None,
         'exactSavedXYZ':exactChart,'roundsToSavedXYZ':savedRounded,
         'exactPeerPlaneFrame':unit,'savedXYZHasExactPeerProjection':exactPlaneChart,
         'sameUVReconstructionAsPeer':ruleExact,'actualFINMatches':actualFIN,'typedLIMITMatches':typedLimits,
         'nativeDomainBoundaryAxes':boundaryAxes}
    out.append(row)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
