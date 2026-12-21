from math import isqrt
import hashlib

def eval_uv(x,t):
    p,d,n,nk=x['shape'];periodic,closed,rat=x['flags']
    assert (p,d,n,nk,periodic,closed,rat)==(1,2,2,2,False,False,False)
    C,K,M=x['arr']
    k=shape(K,M,n,p,nk); raw=W(C)
    p0,p1=[W(w)[0] for w in x['ends']]
    assert k is not None and [p0,p1]==[k[p],k[n]] and p0<=t<=p1 and len(raw)==4
    pts=[raw[:2]+(Q(1),),raw[2:]+(Q(1),)]
    a=(t-p0)/(p1-p0)
    z=tuple((1-a)*x+a*y for x,y in zip(raw[:2],raw[2:]))
    assert point(k,p,pts,t)==z
    return z

def outward_radial_bounds(q,r,scale=10**18):
    assert 0<=q<r*r
    n=isqrt(q.numerator*scale**2//q.denominator)
    a,b=Q(n,scale),Q(n+1,scale)
    assert a*a<=q<b*b
    lo,hi=(r-b)*scale,(r-a)*scale
    return lo.numerator//lo.denominator,-(-hi.numerator//hi.denominator)

def assess(h,digest,e,rawPair,pair):
    f,t,X=rawPair[0];g,k,Y=rawPair[1]
    assert (f,t,g,k)==(49,53,52,45)
    assert all(p['spOriginal']==0 and p['spToleranceWord']=='c2bc928f996e0000' for p in pair)
    x,y=X['edgeTolerance'],Y['edgeTolerance']
    assert x==y
    expected=json.load(open(sys.argv[2]))
    dh=next(([d,w] for q,c,d,w in expected['records'] if q==h and w['edge']['id']==e))
    assert dh[0]==digest and dh[1]['edge']['offset']==x[0] and dh[1]['edge']['bits']==x[2]
    assert dh[1]['edge']['kind']=='positive' and all(v['precision'] is None for v in dh[1]['vertices'])
    tol,=W(x)
    O,A,B0,R=map(W,X['host']);r,=R
    assert sum(a*a for a in A)==sum(b*b for b in B0)==1 and sum(a*b for a,b in zip(A,B0))==0
    assert 0<tol<r
    h0=Y['host'];S=h0['axes'];K=[shape(w['K'],w['M'],w['n'],w['p'],w['nk']) for w in S]
    assert all(k is not None for k in K)
    C=W(h0['c']); dim=h0['dim']; rat=h0['rational'];p=[a['p'] for a in S];n=[a['n'] for a in S]
    pts=[C[i:i+dim]+(() if rat else (Q(1),)) for i in range(0,len(C),dim)]
    assert len(pts)==n[0]*n[1] and all(v[-1]>0 for v in pts)
    ambient=lambda U,V: [sum(U[i]*V[j]*pts[i*n[1]+j][l] for i in range(n[0]) for j in range(n[1])) for l in range(4)]
    bounds=[(k[p0],k[n0]) for k,p0,n0 in zip(K,p,n)]
    store=[(W(a['original']),W(a['extended'])) for a in S]
    t0,t1=[W(t)[0] for t in Y['ends']]
    endpoints=[eval_uv(Y,t) for t in (t0,t1)]
    assert endpoints[0][0]==endpoints[1][0] and sorted([q[1] for q in endpoints])==list(bounds[1])
    assert all(lo<=q[j]<=hi for q in endpoints for j,(lo,hi) in enumerate(bounds))
    assert all(lo<=q[j]<=hi for q in endpoints for j,v in enumerate(store) for lo,hi in v)
    good=[]
    for j in range(1,5):
        t=t0+(t1-t0)*Q(j,5);u,v=eval_uv(Y,t)
        assert (u,v)==tuple((1-Q(j,5))*a+Q(j,5)*b for a,b in zip(*endpoints))
        U,V=[basis(k,p0,span(k,p0,n0,t),t) for k,p0,n0,t in zip(K,p,n,(u,v))]
        pp=ambient(U,V)
        P=tuple(z/pp[3] for z in pp[:3]);D=[x-o for x,o in zip(P,O)]
        q=sum(x*x for x in D)-sum(x*y for x,y in zip(D,A))**2
        qcrit=(r-tol)**2
        assert 0<=q<r*r
        comparison=(q<qcrit)-(q>qcrit)
        ds=outward_radial_bounds(q,r)
        margin=[Q(v,10**18)-tol for v in ds]
        assert comparison==((margin[0]>0)-(margin[1]<0))
        prov=pair[1]['splineSupportEndpoints']['pairedCylinderInteriorSquaredRadialResidual'][j-1]
        assert prov[:3]==[j,-1,exp(r*r-q)]
        good.append({'fractionNumeratorOver5':j,'strictDistanceVsSavedWord':comparison,
                     'distanceBracketAttometres':ds,'thresholdSeparationLowerAttometres':margin[0].numerator*10**18//margin[0].denominator})
    # Collapse the invariant U coordinate before evaluating dense exact
    # witness candidates. Search cannot certify the untested interval.
    uv_u=endpoints[0][0]
    U=basis(K[0],p[0],span(K[0],p[0],n[0],uv_u),uv_u)
    profile=[tuple(sum(U[i]*pts[i*n[1]+j][l] for i in range(n[0])) for l in range(4)) for j in range(n[1])]
    def radial_data(v,k):
        V=basis(K[1],p[1],k,v)
        P=[sum(a*b for a,b in zip(V,z)) for z in zip(*profile)]
        w=P[3];assert w>0
        D=[x-o*w for x,o in zip(P[:3],O)];z=sum(x*a for x,a in zip(D,A))
        q=sum(x*x for x in D)-z*z
        assert q>=0
        return q,w,z
    picks=[]
    for k0 in range(p[1],n[1]):
        a,b=K[1][k0:k0+2]
        if a==b:continue
        for j in range(33):
            v=a+(b-a)*Q(j,32);q,w,z=radial_data(v,k0)
            if q<(r-tol)**2*w*w:
                ds=outward_radial_bounds(q/(w*w),r)
                margin=Q(ds[0],10**18)-tol
                assert margin>0
                picks.append({'vSpan':k0,'fractionNumeratorOver32':j,'distanceBracketAttometres':ds,
                  'thresholdSeparationLowerAttometres':margin.numerator*10**18//margin.denominator})
    picks.sort(key=lambda x:x['distanceBracketAttometres'][0],reverse=True)
    tX=[W(q)[0] for q in X['ends']]
    cv=[eval_uv(X,t) for t in tX]
    assert cv[0][1]==cv[1][1]
    deficit=pair[0]['uv']['literalTurnDeficitBand'][1]
    whole=full_bound(profile,K[1],p[1],n[1],O,A,B0,r,tol,cv[0][1],deficit)

    return {'part':h,'expandedDigest':digest,'edge':e,'edgeWordOffset':x[0],'edgeWordHex':x[2],
            'allNativeDomainsContainLiteralTrim':True,'twoStoredSPOriginalToleranceNulls':True,
            'cylinderSavedEndsBitEqual':pair[0]['savedXYZEndsBitEqual'],
            'splineSavedPointAgreementAtEnds':pair[1]['splineSupportEndpoints']['savedTrimEndpointsExactlyOnEvaluatedCoordinates'],
            'peerActualFiniteTrimFractions':good,'literalVSpanSearchViolations':len(picks),'strongestLiteralVSpanWitness':picks[0] if picks else None,'wholeLiteralTrace':whole,
            'strictSymmetricSeparationWitness':bool(picks) or any(x['strictDistanceVsSavedWord']>0 for x in good)}

# Positivity tests on exact polynomial coefficients, not sample maxima.
def bernstein_from_values(values):
    from math import comb
    n=len(values)-1
    rows=[]
    for i,y in enumerate(values):
        t=Q(i,n)
        rows.append([Q(comb(n,j))*t**j*(1-t)**(n-j) for j in range(n+1)]+list(y))
    for i in range(n+1):
        k=next(k for k in range(i,n+1) if rows[k][i])
        rows[i],rows[k]=rows[k],rows[i]
        v=rows[i][i];rows[i]=[x/v for x in rows[i]]
        for j in range(n+1):
            if j==i:continue
            w=rows[j][i]
            if w:rows[j]=[a-w*b for a,b in zip(rows[j],rows[i])]
    return [tuple(r[n+1:]) for r in rows]

def eval_bern(B,t):
    while len(B)>1:B=[(1-t)*a+t*b for a,b in zip(B,B[1:])]
    return B[0]

def split(B):
    a=[B[0]];b=[B[-1]]
    while len(B)>1:
        B=[(x+y)/2 for x,y in zip(B,B[1:])]
        a.append(B[0]);b.append(B[-1])
    return a,list(reversed(b))

def mul_bern(A,B):
    from math import comb
    n,m=len(A)-1,len(B)-1
    return [sum(Q(comb(n,i)*comb(m,k-i),comb(n+m,k))*A[i]*B[k-i]
                for i in range(max(0,k-m),min(n,k)+1)) for k in range(n+m+1)]

def positive(B,depth=0,limit=12):
    if min(B)>0:return (1,depth)
    if min(B[0],B[-1])<=0 or depth==limit:return None
    a,b=split(B)
    l=positive(a,depth+1,limit);r=positive(b,depth+1,limit)
    return (l[0]+r[0],max(l[1],r[1])) if l and r else None

def halfplane_path(B,depth=0):
    ax,ay=B[0][0],B[1][0]
    assert ax or ay
    P=tuple(q[0]/B[2][0] for q in B[:2])
    R=tuple(q[-1]/B[2][-1] for q in B[:2])
    if all(ax*x+ay*y>0 for x,y in zip(B[0],B[1])):
        return [P,R]
    if depth>=12:return None
    LR=[split(t) for t in B]
    left=halfplane_path([x[0] for x in LR],depth+1)
    right=halfplane_path([x[1] for x in LR],depth+1)
    if not left or not right:return None
    assert left[-1]==right[0]
    return left+right[1:]

def winding(pol):
    assert pol[-1]==pol[0]
    s=0
    for (a,b),(c,d) in zip(pol,pol[1:]):
        z=a*d-b*c
        if b<=0<d:s+=int(z>0)
        elif d<=0<b:s-=int(z<0)
    return s

def full_bound(profile,K,p,n,center,axis,xaxis,r,tol,height,arc_exponent):
    yaxis=tuple(axis[(i+1)%3]*xaxis[(i+2)%3]-axis[(i+2)%3]*xaxis[(i+1)%3] for i in range(3))
    cells=[]
    AX=[]
    parts=[]
    for k in range(p,n):
        a,b=K[k:k+2]
        if a>=b:continue
        def at(t):
            V=basis(K,p,k,a+(b-a)*t)
            Qx,Qy,Qz,w=[sum(a*b for a,b in zip(V,z)) for z in zip(*profile)]
            D=[q-o*w for q,o in zip([Qx,Qy,Qz],center)]
            x,y,z=[sum(a*b for a,b in zip(ax,D)) for ax in (xaxis,yaxis,axis)]
            return x,y,w,z-height*w
        br=bernstein_from_values([at(Q(i,p)) for i in range(p+1)])
        columns=list(map(list,zip(*br)))
        assert tuple(eval_bern(v,Q(1,5)) for v in columns)==at(Q(1,5))
        X,Y,W,Z=columns
        assert min(W)>0
        AX.extend(abs(z/w) for z,w in zip(Z,W))
        T=halfplane_path([X,Y,W]);parts.append(T)
        q=[a+b for a,b in zip(mul_bern(X,X),mul_bern(Y,Y))]
        w2=mul_bern(W,W)
        cells.append((q,w2))
    a=max(AX)
    pbound=r*Q(2)**arc_exponent
    selected=None
    for f in (Q(9,10),Q(95,100),Q(98,100),Q(99,100),Q(999,1000),Q(9999,10000)):
        rr=tol*f
        if tol<=pbound or rr*rr+a*a>=(tol-pbound)**2:continue
        C=[]
        for q,w in cells:
            first=positive([a-(r-rr)**2*b for a,b in zip(q,w)])
            second=positive([(r+rr)**2*b-a for a,b in zip(q,w)])
            if not first or not second:break
            C.append([first,second])
        if len(C)==len(cells):
            selected=f,rr,C
            break
    winding_number=None
    poly_segments=None
    if all(parts):
        P=list(parts[0])
        for part in parts[1:]:
            assert P[-1]==part[0]
            P.extend(part[1:])
        if P[0]==P[-1]:
            winding_number=winding(P)
            poly_segments=len(P)-1
    out={'occupiedVCells':len(cells),'axialDifferenceUpperAttometres':ceil_atto(a),
         'finiteArcOmissionAllowanceAttometres':ceil_atto(pbound),'halfplanePolygonSegments':poly_segments,
         'radialProjectionWinding':winding_number}
    if selected:
        f,rr,C=selected
        x=(rr*rr+a*a)*10**36
        q=isqrt(x.numerator//x.denominator)+1
        root=Q(q,10**18)
        assert root*root>rr*rr+a*a
        upper=root+pbound
        assert upper<tol
        out.update({'uniformRadialFractionOfStoredWord':[f.numerator,f.denominator],
                    'positiveBernsteinLeavesAndMaxDepthByCell':C,
                    'directedSplineToFiniteCylinderUpperAttometres':ceil_atto(upper),
                    'strictSymmetricUpperAttometres':ceil_atto(upper) if winding_number else None,
                    'strictSymmetricBelowStoredEdgeWord':bool(winding_number)})
    return out

def ceil_atto(q):
    q=q*10**18
    return -(-q.numerator//q.denominator)
