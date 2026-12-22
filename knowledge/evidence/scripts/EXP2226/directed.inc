def check_directed(A,P,limit,isPeer):
    W=[]
    for a,b,H,k0 in A:
        weights=[w for *_,w in H]
        assert all(w>0 for w in weights)
        z=[[c[j]-p*c[3] for c in H] for j,p in enumerate(P)]
        F=[sum(v) for v in zip(*(product(K,K) for K in z))]
        Q0=product(weights,weights)
        C=diff(F,[w*limit**2 for w in Q0])
        Q1=max(Q0)
        pending=[(tuple((u,) for u in C),a,b,0)]
        while pending:
            B,l,h,k=pending.pop()
            d=min(w[0] for w in B)
            if d>0:
                W.append(d/Q1+limit**2)
                continue
            m=(l+h)/2
            if exact_polynomial(B,Q(1,2))[0]<=0:
                q=on_actual_peer(m) if isPeer else actual_plane(m)
                T=tuple(x/q[3] for x in q[:3])
                E=d2(T,P)
                return dict(certified=False,reason='candidate in conservative enclosure does not clear tightened bar',
                            testedActualTargetFraction=str(m),nativeRootBranch=(not isPeer or k0 is None
                                or slots(hi-m*(hi-lo))[1]==k0),
                            actualRawAtOrBelowNativeWord=E<=D0**2,
                            actualWithinBothChartWordsByBound=shift<D0 and E<=(D0-shift)**2)
            if k==14:
                return dict(certified=False,reason='subdivision guard withheld')
            L,R=split(B);pending.extend(((L,l,m,k+1),(R,m,h,k+1)))
    D=min(W)
    lower=Q(isqrt(D.numerator*10**24//D.denominator),10**12)
    lower=max(Q(0),lower-shift)
    floor=(lower*10**12).numerator//(lower*10**12).denominator
    assert Q(floor,10**12)>D0
    return dict(certified=True,bothLiteralPlaneCharts=True,lowerDistancePicometres=floor,
                certifiedTargetSubintervals=len(W))


prior,=json.loads(Path(__file__).with_name('e2221-witnesses.json').read_text())
assert prior['edge']==row['edge']==8150 and prior['frame']==row['frame']
assert row['edgeWord'][2]==prior['rawEdgeWordBinary64'] and prior['rootBrackets']==overlap==25
witnesses=sorted(set(tuple(p) for p in prior['strictActualPairViolations']),key=lambda p:(-p[2],p[0],p[1]))
assert len(witnesses)==13
R=[]
for a,b,n in witnesses:
    q1,q2=Q(a),Q(b)
    PL=actual_plane(q1);PE=on_actual_peer(q2)
    u,v=[tuple(x/H[3] for x in H[:3]) for H in (PL,PE)]
    assert d2(u,v)>=(Q(n,10**12)+shift)**2
    for direction,p,C,isPeer in [('planePointToWholePeer',u,BP,True),('peerPointToWholePlane',v,PP,False)]:
        Z=check_directed(C,p,D0+shift,isPeer)
        R.append(dict(direction=direction,planeFraction=a,peerFraction=b,originalPairedLowerPicometres=n,**Z))
out['directedProbesFromAlternativeMap']=R
