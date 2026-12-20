"""Bound the direct source discrepancies and small generator roots, independently of tracing."""
from fractions import Fraction as F
import json
import struct
import sys
import mpmath as mm

iv=mm.iv;iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 85
f=lambda h:F(struct.unpack('<d',bytes.fromhex(h))[0])
def w(x):return list(map(f,x))
def admit(x):return iv.mpf(x.numerator)/iv.mpf(x.denominator)
def vv(x):return list(map(admit,x))
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def mul(a,b):return [x*b for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def ss(a):return sum(x**2 for x in a)
def unit(a):return mul(a,1/iv.sqrt(ss(a)))
def vec_mag(a):return iv.sqrt(ss(a))
def upper(x):return F(mm.libmp.to_rational(x.b._mpi_[1])[0],mm.libmp.to_rational(x.b._mpi_[1])[1])
def lower(x):return F(mm.libmp.to_rational(x.a._mpi_[0])[0],mm.libmp.to_rational(x.a._mpi_[0])[1])
def scaled(x,d=50):
    lo,hi=lower(x)*10**d,upper(x)*10**d
    return [lo.numerator//lo.denominator,-((-hi.numerator)//hi.denominator)]
def sign(x):
    return 1 if x>0 else -1 if x<0 else 0
def exact_length2(a,b):return sum((x-y)**2 for x,y in zip(a,b))
def fixed_point_gap(points,pt):
    return [j for j,p in enumerate(points)if p==pt]
def audit(row):
    v=row['stored'];s={a['type']:a for a in v['supports']}
    cyl,tor=s['CYLINDER'],s['TORUS']
    C,A,r=vv(w(cyl['p'])),unit(vv(w(cyl['a']))),admit(f(cyl['r']))
    Q,Z,R,a=vv(w(tor['p'])),unit(vv(w(tor['a']))),admit(f(tor['R'])),admit(f(tor['r']))
    assert r>0 and R>a and a>0
    chart=[w(x)for x in row['chart']]
    ends=[w(x[1][0])for x in (v['start'],v['end'])]
    edgepts=[w(x[0])for x in v['vertices']]
    assert v['start'][0]=='T' and v['end'][0]=='L'
    def evaluate(z,E):
        q=sub(E,Q);v0=dot(q,Z);H=sub(q,mul(Z,v0));n=vec_mag(H)
        assert n>0
        minor=iv.sqrt((n-R)**2+v0**2)
        assert minor>0
        g=dot(Z,A);b=dot(H,A)/n
        return minor-a,((n-R)*b+v0*g)/minor
    def at(role,idx,x):
        P=vv(x); W=sub(P,C); z=dot(A,W); d=sub(W,mul(A,z));rat=vec_mag(d);Y=add(C,add(mul(unit(d),r),mul(A,z)))
        dr=rat-r;tc,dc=evaluate(0,P);tc1,d0=evaluate(0,Y)
        rec=dict(role=role,ordinal=idx,rawCylinderSignedMetresTimes1e50=scaled(dr),
            rawTorusSignedMetresTimes1e50=scaled(tc),projectedCylinderTorusSignedMetresTimes1e50=scaled(tc1))
        if role!='chart':
            rec.update(chartExactMatches=fixed_point_gap(chart,x),
                 vertexExactMatches=fixed_point_gap(edgepts,x),
                 limitExactMatches=fixed_point_gap(ends,x))
        # Check a small axial slab using direct signed tube-distance and the
        # analytic derivative, not the quartic or subdivisions of a polyline.
        eps=F(1,10**9); l,h=-eps,eps
        def fun(t):
            if isinstance(t,F):t=admit(t)
            return evaluate(t,add(Y,mul(A,t)))
        a0=sign(fun(l)[0]);b0=sign(fun(h)[0])
        slab=iv.mpf([admit(l).a,admit(h).b]);fs,ds=fun(slab);s0=sign(ds)
        rec['rootDerivativeSignOnPlusMinus1nm']=s0
        rec['rootBracketSignEnds']=[a0,b0]
        if s0 and a0*b0<0:
            try:
                while h-l>F(1,10**42):
                    m=(h+l)/2;sm=sign(fun(m)[0])
                    if not sm:break
                    if sm==a0:l=m
                    else:h=m
            except ArithmeticError:pass
            assert h-l<=F(1,10**42)
            delta=iv.mpf([admit(l).a,admit(h).b])
            dis=iv.sqrt(delta**2+dr**2)
            rec.update(axialRootCorrectionMetresTimes1e50=scaled(delta),
                       rawPointToCertifiedGeneratorRootMetresTimes1e50=scaled(dis),
                       provedOneLocalRoot=True)
        else:
            rec['provedOneLocalRoot']=False
        return rec
    cases=[at('T-limit',0,ends[0]),at('L-limit',1,ends[1])]+[at('EDGE vertex',i,x)for i,x in enumerate(edgepts)]+[at('chart',i,x)for i,x in enumerate(chart)]
    match=[[exact_length2(p,x) for x in ends]for p in edgepts]
    return {'h':row['h'],'edge':row['edge'],'curve':row['curve'],'code':row['code'],'cases':cases,
      'nearestLimitForEachRawVertex':[min(range(2),key=lambda j:m[j])for m in match],
      'vertexToLimitMetresTimes1e50':[[scaled(iv.sqrt(admit(d)))for d in m]for m in match],
      'spinAxisNormSquaredExactlyOne':dot(w(tor['a']),w(tor['a']))==1,
      'cylinderAxisNormSquaredExactlyOne':dot(w(cyl['a']),w(cyl['a']))==1}
p=[json.loads(x) for x in open(sys.argv[1])]
z=[audit(r)for r in p if r['h'].startswith('678a73af') and r['edge']in (3123,3137)]
assert len(z)==2
print(json.dumps(z,sort_keys=True,separators=(',',':')))
