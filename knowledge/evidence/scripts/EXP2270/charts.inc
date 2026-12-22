def hull_add(a,b):return a[0]+b[0],a[1]+b[1]
def scale_box(a,x):return min(a[0]*x,a[1]*x),max(a[0]*x,a[1]*x)
def norm_bounds(x):
    assert x>=0
    s=10**18
    k=isqrt(x.numerator*s*s//x.denominator)
    return Q(k,s),Q(k+(Q(k,s)**2<x),s)
def box_dist(a,b):
    d=[(x1-y2,x2-y1) for (x1,x2),(y1,y2) in zip(a,b)]
    lo=sum(0 if x<=0<=y else min(x*x,y*y) for x,y in d)
    hi=sum(max(x*x,y*y) for x,y in d)
    return norm_bounds(lo)[0],norm_bounds(hi)[1]
def signed_length(v,w):
    l,h=v
    assert l<=h
    return dict(attometres=[int(l*10**18),int(h*10**18)],comparison=-1 if h<w else 1 if l>w else 0)
def singleton(P):return [(x,x) for x in P]
def unit_inverse(v):
    l,h=sqrt_iv(inner(v,v))
    return 1/h,1/l
def interp(a,b,t):return tuple(x+t*(y-x) for x,y in zip(a,b))

def raw_affine(side_row, evaluate, par):
    assert side_row['finiteNonemptyCanonicalInterval'] and side_row['occupiedPcurveSpans']==1
    assert side_row['pcurveDegree']==1 and not side_row['pcurvePeriodic'] and not side_row['pcurveRational']
    a,b=map(evaluate,par)
    assert a!=b and evaluate(sum(par)/2)==interp(a,b,Q(1,2))
    return a,b

def mixed(e,p,q,P,S1,up,us,bp,bs,pt,pv,qt,qv):
    pp=raw_affine(P,up,bp); cp=raw_affine(S1,us,bs)
    O,A,X=map(F,q['input']['cylinder']);r,=F(q['input']['radius'])
    if not (r>0 and inner(A,A)==inner(X,X)==1 and inner(A,X)==0):
        return {'refusal':'cylinder axis and reference are not exactly orthonormal'}
    if max(abs(u[0]) for u in cp)>16:
        return {'refusal':'longitude outside Taylor domain'}
    _,_,(P0,N,Z,Y,J)=plane_inputs(p['input'])
    if not all(inner(w,w)>0 for w in (N,Z,J,Y)):
        return {'refusal':'degenerate plane chart'}
    W=word(e['edgeWord'])
    delta=cp[1][0]-cp[0][0]
    U=cross(A,X)
    assert inner(U,U)==1 and inner(A,U)==inner(X,U)==0
    Cs=lambda f:point_boxes(*interp(*cp,f),O,A,X,U,r)
    faces=[(pt,pv,p),(qt,qv,q)]
    savedOrder=[[[d2(a,b)<word(w)**2 for a,b,w in zip(t,v,g['vertexWords'])],
                [d2(a,b)<word(w)**2 for a,b,w in zip(t,v[::-1],g['vertexWords'][::-1])]] for t,v,g in faces]
    assert all(all(ok) and not any(bad) for ok,bad in savedOrder)
    cy=[Cs(Q(j)) for j in (0,1)]
    record=dict(planeReferenceExactPerpendicular=inner(N,Z)==0,
                storedCylinderUV=['constant' if not delta else 'varying','constant' if cp[0][1]==cp[1][1] else 'varying'],
                savedVertexOrderGuards=savedOrder,edgeWord=e['edgeWord'],
                planeVertexWords=p['vertexWords'],cylinderVertexWords=q['vertexWords'],
                cylinderEndpointsVsOwnVertex=[signed_length(box_dist(b,singleton(v)),word(w))
                                             for b,v,w in zip(cy,qv,q['vertexWords'])])
    record['charts']={}
    for name,BX,BY,sx,sy in (
        ('rawAffine',Z,Y,(Q(1),Q(1)),(Q(1),Q(1))),
        ('orthonormalProjected',J,Y,unit_inverse(J),unit_inverse(Y))):
        def plane(f):
            u,v=interp(*pp,f)
            return [hull_add((o,o),hull_add(scale_box(sx,u*x),scale_box(sy,v*y)))
                    for o,x,y in zip(P0,BX,BY)]
        def gap(f):
            return box_dist(Cs(f),plane(1-f))
        t0,t1=gap(Q(0)),gap(Q(1))
        m=max(t0[0],t1[0]); upper=max(t0[1],t1[1])
        cells=1
        if delta:
            # A vector-valued twice differentiable function deviates from its
            # endpoint chord by at most max(norm(second derivative))*width^2/8.
            # Axial and plane terms are affine. The circular term contributes r*delta^2.
            for n in (1,2,4,8,16):
                cells=n
                bounds=[t0]+[gap(Q(k,n)) for k in range(1,n)]+[t1]
                m=max(q[0] for q in bounds)
                U0=max(q[1] for q in bounds)+r*delta**2/(8*n*n)
                upper=norm_bounds(U0**2)[1]
                if m>W or upper<W:break
        wrong=[box_dist(b,plane(Q(j))) for j,b in enumerate(cy)]
        bounds=[signed_length(g,word(w)) for g,w in zip((box_dist(plane(Q(j)),singleton(k)) for j,k in enumerate(pv)),p['vertexWords'])]
        record['charts'][name]=dict(wholeIdentityMatched=signed_length((m,upper),W),certifiedSubintervals=cells,
            identityOrderedEndpoints=[signed_length(g,W) for g in (t0,t1)],
            wrongOrderEndpoints=[signed_length(g,W) for g in wrong],planeEndpointsVsOwnVertex=bounds,
            chartLiesInLiteralPlane=bool(name=='orthonormalProjected' or inner(N,Z)==0))
    return record
