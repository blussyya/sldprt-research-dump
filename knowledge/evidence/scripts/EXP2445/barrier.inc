def test_peak_correspondence():
    peak,=json.loads(Path(__file__).with_name('peak.json').read_text())
    assert peak['edge']==row['edge'] and peak['frame']==row['frame']
    K={(Q(0),Q(0)),(Q(1),Q(1))}
    for d in peak['directedPeakProbes']:
        for z in d['selectedPeakProbes']:
            assert z['actualFiniteWitnessBelowWord']
            a,b=(Q(z[k]) for k in ('source','target'))
            K.add((a,b) if d['direction']=='planeToPeer' else (b,a))
    K=sorted(K)
    assert len(K)==50
    for i,((a,b),(c,d)) in enumerate(zip(K,K[1:])):
        if a==c and b!=d:
            return dict(firstRepeatedSourceIndex=i)
        if b>d:
            return dict(firstExactInversionIndex=i)
    def real(f,t):
        H=f(t);assert H[3]>0
        return [x/H[3] for x in H[:3]]
    def actual(a,b):
        return d2(real(actual_plane,a),real(on_actual_peer,b))
    lo=(D0-shift)**2;hi=(D0+shift)**2
    assert all(actual(a,b)<lo for a,b in K)
    Akn=sorted({v for a,b,C,k in PP for v in (a,b)})
    Bkn=sorted({v for a,b,C,k in BP for v in (a,b)})
    def pieces(P,a,b):
        out=[restrict(C,(a-l)/(r-l),(b-l)/(r-l)) for l,r,C,k in P if l<=a<=b<=r]
        assert out and all(all(h[3]>0 for h in z) for z in out)
        return out
    def polynomial(A,B):
        u=[x[3] for x in A];v=[x[3] for x in B]
        w=product(u,v)
        xy=[[a-b for a,b in zip(product([x[j] for x in A],v),product(u,[x[j] for x in B]),strict=True)] for j in range(3)]
        return tuple((sum(x)-lo*s,) for x,s in zip(zip(*(product(t,t) for t in xy)),product(w,w),strict=True))
    cfg=dict(anchors=len(K),strictlyIncreasingPlane=True,nondecreasingPeer=True,endpoints=[[str(x) for x in K[0]],[str(x) for x in K[-1]]],
             allAnchorsReboundExactlyInsideBothCharts=True,coveredBeforeStop=0,maximumSubdivisionDepth=12)
    for i,((a,b),(c,d)) in enumerate(zip(K,K[1:])):
        cuts={Q(0),Q(1)}
        cuts.update((x-a)/(c-a) for x in Akn if a<x<c)
        if b<d:cuts.update((x-b)/(d-b) for x in Bkn if b<x<d)
        for l,r in zip(sorted(cuts),sorted(cuts)[1:]):
            a0,a1=a+(c-a)*l,a+(c-a)*r;b0,b1=b+(d-b)*l,b+(d-b)*r
            J=[polynomial(X,Y) for X in pieces(PP,a0,a1) for Y in pieces(BP,b0,b1)]
            stack=[(l,r,J,0)]
            while stack:
                l0,r0,U,depth=stack.pop()
                if all(all(v[0]<0 for v in z) for z in U):continue
                t=(l0+r0)/2
                p,q=a+(c-a)*t,b+(d-b)*t
                R=actual(p,q)
                if R>hi or depth>=12:
                    lower=Q(isqrt(R.numerator*10**24//R.denominator))-shift*10**12
                    reason='strict actual interior violation for this map' if R>hi else 'uncertain enclosure at depth guard'
                    return cfg|dict(wholeCertificate=False,stop=reason,anchorPair=i,
                        subinterval=[[str(a+(c-a)*v),str(b+(d-b)*v)] for v in (l0,r0)],actualFractions=[str(p),str(q)],
                        actualPairLowerPicometres=lower.numerator//lower.denominator,
                        actualPairAboveWordOnBothCharts=R>hi,peerBranchCandidateCount=len(U))
                splits=[split(z) for z in U]
                stack.extend(((t,r0,[z[1] for z in splits],depth+1),(l0,t,[z[0] for z in splits],depth+1)))
            cfg['coveredBeforeStop']+=1
    return cfg|dict(wholeCertificate=True)
out['peakAnchoredMonotoneMap']=test_peak_correspondence()
