from fractions import Fraction as F
from collections import Counter,defaultdict
import json,lzma,struct,sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=int(sys.argv[2])
prior={(p['h'],p['config'],p['edge']) for p in json.load(lzma.open(sys.argv[1],'rt')) if p.get('exactCircFrame') is False}

def f(w): return F(struct.unpack('<d',bytes.fromhex(w))[0])
def v(x): return list(map(f,x))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def sub(a,b): return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def vi(x):return [iv.mpf(y.numerator)/y.denominator for y in x]
def norm(x):return iv.sqrt(sum(y**2 for y in x))
def unit(x):
 y=vi(x);n=norm(y);return [z/n for z in y]
def bounds(x,scale=10**42):
 a,b=(F(*to_rational(s))*scale for s in x._mpi_)
 return [max(0,a.numerator//a.denominator),-((-b.numerator)//b.denominator)]

def examine(p):
    q=p['source']
    A,X,C=map(v,[q['axis'],q['x'],q['centre']])
    g=dot(A,X)
    assert g and dot(A,A)>0 and dot(X,X)>0
    R=f(q['radius']);assert R>0
    keepA=sub([x*dot(A,A) for x in X],[z*g for z in A])
    keepX=sub([z*dot(X,X) for z in A],[x*g for x in X])
    y=cross(A,X);assert any(y)
    at,xt,yt,xa=map(unit,[A,X,y,keepA])
    rawy=cross(at,xt)
    ri,=vi([R]);ci=vi(C)
    pars=vi(v(q['parameters']))
    P=list(map(v,q['points']))
    V=list(map(v,q['vertices'])) if q['vertices'] else None
    def ev(t,U,W):
        a,b=ri*iv.cos(t),ri*iv.sin(t)
        return [p+a*x+b*y for p,x,y in zip(ci,U,W)]
    mods={'literal normalization':[xt,rawy],'retain source axis':[xa,yt],'retain source x direction':[xt,yt]}
    pred={name:[ev(t,U,W)for t in pars] for name,(U,W) in mods.items()}
    def errors(points):
        if points is None:return None
        return {name:[bounds(norm(sub(a,vi(b)))) for a,b in zip(value,points)]for name,value in pred.items()}
    def preferred(d):
        if d is None:return None
        M={k:[max(p[i] for p in z)for i in (0,1)]for k,z in d.items()}
        w=[k for k,(lo,hi) in M.items() if all(hi<other[0] for k1,other in M.items() if k1!=k)]
        return w[0] if w else 'unresolved'
    dp=errors(P);dv=errors(V)
    faces=[]
    for t in p['finRoles']:
        info={k:t[k] for k in ('face','sense','ownerSurface','curveOverride','coupledPCurveCount','otherCoupledPCurveCount')}
        if t['plane']:
            N,O=map(v,[t['plane']['n'],t['plane']['p']])
            info.update(centerExactlyInPlane=dot(N,sub(C,O))==0,
                   parallelRawAxis=not any(cross(N,A)),parallelRetainedXNormal=not any(cross(N,keepX)),
                   wrapperPointsInPlane=[dot(N,sub(z,O))==0 for z in P],
                   verticesInPlane=[dot(N,sub(z,O))==0 for z in V] if V else None,
                   wrapperPlaneDistance=[bounds(abs(dot(vi(sub(z,O)),unit(N)))) for z in P],
                   vertexPlaneDistance=[bounds(abs(dot(vi(sub(z,O)),unit(N)))) for z in V] if V else None)
        faces.append(info)
    return dict({k:p[k] for k in ('h','group','config','code','edge','wrapper','circle','vertexMode')},
                rawAxisXDotSign=(g>0)-(g<0),rawPlaneAmplitude=bounds(ri*abs(dot(at,xt))),
                xRetainedVsAxisNormalChange=bounds(norm(sub(at,unit(keepX)))),faces=faces,
                wrapperErrors=dp,vertexErrors=dv,wrapperClosest=preferred(dp),vertexClosest=preferred(dv))

P=json.load(sys.stdin)
out=[]
for p in P:
    k=(p['h'],p['config'],p['edge'])
    if k in prior:
        prior.remove(k)
        out.append(examine(p))
assert not prior and len(out)==255
print(json.dumps(out,sort_keys=True,separators=(',',':')))
