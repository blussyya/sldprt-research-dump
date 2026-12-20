"""Bound the seam under literal rational angles and refuse polynomial-circle identity."""
from fractions import Fraction as F
import json
import sys
import mpmath as mm

iv=mm.iv;iv.dps=int(sys.argv[1])if len(sys.argv)>1 else 80

def iy(x):
    x=F(x)
    return iv.mpf(x.numerator)/iv.mpf(x.denominator)

def cuts(q,scale=10**50):
    a=F(*mm.libmp.to_rational(q.a._mpi_[0]))*scale
    b=F(*mm.libmp.to_rational(q.b._mpi_[1]))*scale
    return [a.numerator//a.denominator,-((-b.numerator)//b.denominator)]

def polynomial_cell(K,C,p,i,t):
    assert K[i]<t<K[i+1]
    P=list(C[i-p:i+1])
    for k in range(1,p+1):
        for j in range(p,k-1,-1):
            lo=K[i-p+j];hi=K[i+j+1-k]
            x=(t-lo)/(hi-lo)
            P[j]=tuple(a*(1-x)+b*x for a,b in zip(P[j-1],P[j]))
    return P[-1]

def audit(r):
    if 'spinAngleEndpoints' not in r:return r
    a,b=map(F,r.pop('spinAngleEndpoints'))
    major=r.pop('spinRadiusLowerBaseSquared')
    minor=iy(r.pop('minorRadius'))
    q0=F(int(major['n']))*F(2)**major['exp']
    q=iv.sqrt(iy(q0))
    delta=2*iv.pi-iy(abs(b-a))
    assert delta>0 and q>minor
    phase=r.pop('spinPhase')
    assert isinstance(phase,(int,float))
    spinSeam=2*iv.sin(delta/2)*iv.mpf([(q-minor).a,(q+minor).b])
    assert spinSeam>0
    v=r.pop('peerPolynomial');C=[tuple(F(x)for x in v['control'][i:i+2])for i in range(0,len(v['control']),2)]
    K=[F(k)for k,m in zip(v['knots'],v['mult'])for _ in range(m)];p=v['degree'];n=v['count']
    assert p==2 and len(K)==n+p+1
    witness=None
    for i in range(p,n):
        lo,hi=K[i:i+2]
        if hi<=lo:continue
        xyz=[polynomial_cell(K,C,p,i,lo+(hi-lo)*F(k,4))for k in (1,2,3)]
        if len(set(xyz))>1:
            witness=i;break
    assert witness is not None
    return r|{'nativeAngleDeficitRadiansTimes1e50':cuts(delta),'strictSpinSeamMetresTimes1e50':cuts(spinSeam),
              'peerNonconstantOpenPolynomialCell':witness,
              'peerCannotLieOnSameNonconstantCircleOnThatCell':True,
              'oneLiteralRevolutionPeriodForSpinChart':False}

print(json.dumps([audit(x)for x in json.load(sys.stdin)],sort_keys=True,separators=(',',':')))
