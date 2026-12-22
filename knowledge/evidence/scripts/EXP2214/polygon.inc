def polygon(i, O, N):
    if not (3<=len(i)<=16 and all(a['typedCurve']=='LINE' for a in i)):
        return None
    if len({a['edge'] for a in i})!=len(i) or len({a['start'] for a in i})!=len(i) or any(
        a['start'] is None or a['end']!=b['start'] for a,b in zip(i,i[1:]+i[:1])):
        return None
    rows=[line(a,O,N) for a in i]
    if any(a is None for a in rows):return None
    P=[a for a,b in rows];n=len(P)
    assert all(b==p for (_,b),p in zip(rows,P[1:]+P[:1]))
    if len({tuple(p) for p in P})!=n:return None
    tests=[]
    for j,(a,b) in enumerate(rows):
        D=sub(b,a)
        signs={sign(dot(cross(D,sub(p,a)),N)) for k,p in enumerate(P) if k not in (j,(j+1)%n)}
        if len(signs)!=1 or 0 in signs:return None
        tests.extend(signs)
    if len(set(tests))!=1:return None
    return (P,tests[0])


def polygon_with_holes(P,ori,N,rings):
    for a,b in zip(P,P[1:]+P[:1]):
        normal=mul(cross(N,sub(b,a)),ori)
        L=sq(normal)
        assert L>0
        for _,A,B,r,k in rings:
            for c in (A,B):
                q=dot(normal,sub(c,a))
                if q<=0 or q*q<=r*r*L:return 'insideMarginNotStrict'
    if any(segd2(a,b,c,d)<=(r+t)**2 for j,(_,a,b,r,_) in enumerate(rings) for _,c,d,t,_ in rings[j+1:]):
        return 'roundHoleDistanceNotStrict'
    if any(k==ori for _,a,b,r,k in rings):return 'roundHoleDirectionNotOpposite'
    return 'completeConvexPolygonOutline'
