def outward(a,b,scale=10**18):
    assert 0<=a<=b
    l=isqrt(a.numerator*scale**2//a.denominator)
    h=isqrt(b.numerator*scale**2//b.denominator)
    h+=Q(h,scale)**2<b
    return [l,h]

def angle_bounds(a,b):
    scale=10**18
    return [a.numerator*scale//a.denominator,-((-b.numerator*scale)//b.denominator)]

def absolute(box):
    a,b=box
    return (Q(0) if a<=0<=b else min(abs(a),abs(b)),max(abs(a),abs(b)))

def finite_circle(r,T,V,t,pl,cy):
    M,N,X,(rad,)=map(F,r['circle'])
    q,n=map(F,pl['plane'])
    O,A,C,(R,)=map(F,cy['cylinder'])
    assert orthogonal(N,X) and rad>0 and sq(n)>0 and sq(A)>0 and R>0
    Y=cross(N,X)
    assert sq(Y)==1 and inner(N,Y)==inner(X,Y)==0
    assert r['trimSense']==r['basisSense']=='+' and r['rawSenseChecked']
    assert 0<=t[0]<t[1]<=16
    lp,hp=pi_bracket()
    assert t[0]<2*lp
    width=t[1]-t[0]
    if width<2*lp:
        domain={'oneTurnComparison':'below','shortfallAttoradians':angle_bounds(2*lp-width,2*hp-width)}
    elif width>2*hp:
        domain={'oneTurnComparison':'above','excessAttoradians':angle_bounds(width-2*hp,width-2*lp)}
    else:
        domain={'oneTurnComparison':'not separated'}
    P=[point_boxes(a,Q(0),M,N,X,Y,rad) for a in t]
    saved=[box_dist2(a,b) for a,b in zip(P,T)]
    reverse=[box_dist2(a,b) for a,b in zip(P,T[::-1])]
    distance=[]
    for b,v,s in zip(P,V,r['sides']):
        lo,hi=box_dist2(b,v)
        w=s['tolerance']
        distance.append(dict(attometres=outward(lo,hi),wordKind=w[0],
                             exactNonzero=lo>0,wordComparison=None if w[0]!='positive' else -1 if hi<word(w)**2 else 1 if lo>word(w)**2 else 0))
    plane=[inner(diff(M,q),n),rad*inner(X,n),rad*inner(Y,n)]
    C0=radial(M,O,A)
    C1=radial(plus_scaled((Q(0),)*3,X,rad),(Q(0),)*3,A)
    C2=radial(plus_scaled((Q(0),)*3,Y,rad),(Q(0),)*3,A)
    # Fourier coefficients of squared radial distance minus radius squared.
    cyl=[sq(C0)+(sq(C1)+sq(C2))/2-R**2,2*inner(C0,C1),2*inner(C0,C2),
         (sq(C1)-sq(C2))/2,inner(C1,C2)]
    assert not any(cyl)
    samples=[]
    for a in [t[0],sum(t)/2,t[1]]:
        c,s=trig(a)
        lo,hi=absolute(add((plane[0],plane[0]),add(mul(c,plane[1]),mul(s,plane[2]))))
        samples.append(outward(lo**2/sq(n),hi**2/sq(n)))
    return dict(domain=domain,sameRawVertex=r['sides'][0]['vertex']==r['sides'][1]['vertex'],
                evaluatedEndsVsSavedTrimAttometres=[outward(*z) for z in saved],
                exactNonzeroVsSavedTrim=[lo>0 for lo,hi in saved],
                orderedCloserThanReversedSavedXYZ=[a[1]<b[0] for a,b in zip(saved,reverse)],
                evaluatedEndsVsActualVertex=distance,wholeCarrierOnActualPlane=not any(plane),
                wholeCarrierOnActualCylinder=not any(cyl),planeDistanceWitnessAttometres=samples,
                wholeCarrierConstantNonzeroPlaneDistanceAttometres=outward(*([plane[0]**2/sq(n)]*2)) if plane[0] and not any(plane[1:]) else None,
                finiteArcPassesSingleTurnGuard=width<2*lp)
