def directed(A,P,limit):
    W=[]
    for a,b,H,_ in A:
        weights=[w for *_,w in H]
        assert all(w>0 for w in weights)
        z=[[c[j]-p*c[3] for c in H] for j,p in enumerate(P)]
        F=[sum(v) for v in zip(*(product(K,K) for K in z))]
        Q0=product(weights,weights);C=diff(F,[w*limit**2 for w in Q0])
        Q1=max(Q0)
        pending=[(tuple((u,) for u in C),0)]
        while pending:
            B,k=pending.pop();d=min(w[0] for w in B)
            if d>0:
                W.append(d/Q1+limit**2);continue
            if exact_polynomial(B,Q(1,2))[0]<=0:
                return dict(certified=False,reason='a candidate in the conservative enclosure does not clear the tightened bar')
            if k==14:
                return dict(certified=False,reason='subdivision guard withheld')
            L,R=split(B);pending.extend(((L,k+1),(R,k+1)))
    D=min(W)
    lower=Q(isqrt(D.numerator*10**24//D.denominator),10**12)
    lower=max(Q(0),lower-shift)
    floor=(lower*10**12).numerator//(lower*10**12).denominator
    assert Q(floor,10**12)>D0
    return dict(certified=True,bothLiteralPlaneCharts=True,lowerDistancePicometres=floor,
                certifiedTargetSubintervals=len(W))


if out['failedPointAt']:
    q=Q(out['failedPointAt']['fraction'])
    directedRows=[]
    for f in sorted({q,q/2,q*Q(3,2),2*q}):
        tau=sum(i1(f))/2;Pi=on_actual_peer(tau)
        tau0=sum(i0(f))/2;HP=actual_plane(tau0)
        for direction,u,H,target in [('peerPointToWholePlane',tau,Pi,PP),('planePointToWholePeer',tau0,HP,BP)]:
            P=tuple(x/H[3] for x in H[:3]);Z=directed(target,P,D0+shift)
            directedRows.append(dict(direction=direction,normalizedProgress=str(f),storedTraceFraction=str(u),**Z))
    out['directedProbes']=directedRows
