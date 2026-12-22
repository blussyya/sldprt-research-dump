def normalized_lift(p0,X,Y,J,N,up,bp,vertices,words,proof,edge):
    assert inner(N,X)==0 and X==J
    assert not any(p0['flags'])
    control=F(p0['C']);assert len(control)%2==0
    M=[max(map(abs,control[i::2])) for i in range(2)]
    def norm_error(w):
        lo,hi=sqrt_iv(inner(w,w))
        return max(abs(lo-1),abs(hi-1))
    extra=sum(m*norm_error(v) for m,v in zip(M,(X,Y)))
    U=Q(proof['upperDistancePicometreCeiling'],10**12)+extra
    assert proof['allBelowEdgeWord']
    maxfm=extra*10**15
    endpoint=[]
    O=F(p0['plane'][0])
    for p,V,T in zip(bp,vertices,words):
        u,v=up(p);l,h=normalized_gap(u,v,O,J,Y,V)
        endpoint.append({'vsOwnVertexWord':-1 if h<T*T else 1 if l>T*T else 0,'exactDisagreement':l>0})
    return {'extraChartDisplacementFemtometreCeiling':-((-maxfm.numerator)//maxfm.denominator),
            'samePairingStrictlyBelowEdgeWord':U<edge,
            'upperDistancePicometreCeiling':-((-U.numerator*10**12)//U.denominator), 'endpointChecks':endpoint}
