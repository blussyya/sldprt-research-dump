"""Check literal constant-U and constant-V splines against the peer plane."""
import json
from math import comb
from pathlib import Path
import sys

text=Path(sys.argv[1]).read_text()
pre,split,_=text.partition('\nprior=')
assert split
ns={}
exec(compile(pre,sys.argv[1],'exec'),ns)
Q=ns['Q']
num=ns['num']
dot=lambda p,q: sum(a*b for a,b in zip(p,q))
sign=lambda x:(x>0)-(x<0)


def bernstein(p,k,t):
    return comb(p,k)*t**k*(1-t)**(p-k)


def coefficients(f,p,a,b):
    ts=[Q(i+1,p+2) for i in range(p+1)]
    rows=[[bernstein(p,j,t) for j in range(p+1)]+[f(a+(b-a)*t)] for t in ts]
    for j in range(p+1):
        pivot=next(i for i in range(j,p+1) if rows[i][j])
        rows[j],rows[pivot]=rows[pivot],rows[j]
        divisor=rows[j][j]
        rows[j]=[x/divisor for x in rows[j]]
        for i in range(p+1):
            if i==j:continue
            k=rows[i][j]
            rows[i]=[x-k*y for x,y in zip(rows[i],rows[j])]
    out=[r[-1] for r in rows]
    for t in [Q(1,2),Q(1,2*p+3),Q(2*p+2,2*p+3)]:
        assert sum(bernstein(p,j,t)*q for j,q in enumerate(out))==f(a+(b-a)*t)
    return out


def contract(s,param,o,n,axis):
    axes,ctrl=s
    nu,nv=(x[1] for x in axes)
    fixed,free=axes[axis],axes[1-axis]
    fixed_index,F=ns['boor_coeff'](fixed,param[axis])
    assert (fixed_index,F)==ns['independent_basis'](fixed,param[axis])
    M=free[1]
    controls=[]
    for j in range(M):
        r=[Q(0)]*4
        for i,w in enumerate(F,fixed_index):
            p=ctrl[i*nv+j if axis==0 else j*nv+i]
            for b in range(4):r[b]+=w*p[b]
        assert r[3]>0
        controls.append(tuple(r))
    p,m,k,original,extended=free
    native=(k[p],k[m])
    typed=(max(native[0],original[0],extended[0]),min(native[1],original[1],extended[1]))
    assert typed[0]<typed[1] and typed[0]<=param[1-axis]<=typed[1]
    a0=(p,m,k,native,native)
    x,y=axes
    expanded=(a0,y) if axis==1 else (x,a0)
    z=dot(o,n)
    signed=tuple(dot(h[:3],n)-h[3]*z for h in controls)
    sample=[]
    verify_count=0
    def q(t,verify=False):
        nonlocal verify_count
        i,W=ns['boor_coeff'](a0,t)
        assert (i,W)==ns['independent_basis'](a0,t)
        f=sum(w*signed[j] for j,w in enumerate(W,i))
        if verify:
            w0=sum(w*controls[j][3] for j,w in enumerate(W,i))
            uv=(param[0],t) if axis==0 else (t,param[1])
            actual=ns['direct_homogeneous']((expanded,ctrl),*uv)
            assert f/w0==dot(actual,n)-z and w0>0
            verify_count+=1
        return f
    free_seed=param[1-axis]
    assert not q(free_seed,True)
    cells=[]
    for i in range(p,m):
        a,b=k[i:i+2]
        if a==b:continue
        h=coefficients(q,p,a,b)
        q((a+b)/2,True)
        a1,b1=max(a,typed[0]),min(b,typed[1])
        clipped=None
        if a1<b1:
            v=h if a1==a and b1==b else coefficients(q,p,a1,b1)
            clipped=[a1!=a or b1!=b,[sign(t) for t in v],sign(q((a1+b1)/2,True))]
        cells.append({'span':i,'fullSigns':[sign(x) for x in h],
                      'fullEndpointLimitSigns':[sign(h[0]),sign(h[-1])],
                      'literalKnotValueSigns':[sign(q(a)),sign(q(b))],
                      'typedClip':clipped,'containsSeedClosed':a<=free_seed<=b,
                      'containsSeedOpen':a<free_seed<b,
                      'probesBelowAboveSeed':([sign(q((a+free_seed)/2,True)),sign(q((free_seed+b)/2,True))]
                                               if a<free_seed<b else None)})
    whole=not any(signed)
    cells_zero=all(not any(x['fullSigns']) for x in cells)
    assert whole==cells_zero
    return {'fixedAxis':'U' if axis==0 else 'V','nativeDegree':p,'signedControlSigns':[sign(x) for x in signed],
            'nativeCells':cells,'wholeNativeInterval':whole,
            'wholeTypedInterval':all(not any(x['typedClip'][1]) for x in cells if x['typedClip']) and
                                 not q(typed[0],True) and not q(typed[1],True),
            'seedCellOpenZeros':sum(x['containsSeedOpen'] and not any(x['fullSigns']) for x in cells),
            'exactUncontractedSpotChecks':verify_count}


def trimmed(a):
    a=list(a)
    while a and not a[-1]:a.pop()
    return a


def power(coeff):
    d=len(coeff)-1
    return trimmed(sum(coeff[i]*comb(d,i)*comb(d-i,j-i)*(-1)**(j-i) for i in range(j+1)) for j in range(d+1))


def peval(poly,x):
    n=Q(0)
    for q in reversed(poly):n=n*x+q
    return n


def rem(a,b):
    a=trimmed(a); b=trimmed(b)
    assert b
    while len(a)>=len(b):
        k=len(a)-len(b);r=a[-1]/b[-1]
        for i,x in enumerate(b):a[i+k]-=x*r
        a=trimmed(a)
    return a


def gcd(a,b):
    a=trimmed(a);b=trimmed(b)
    while b:a,b=b,rem(a,b)
    return [x/a[-1] for x in a] if a else []


def derivative(a):
    return [i*x for i,x in enumerate(a) if i]


def quotient_linear(a,r):
    assert len(a)>1
    b=[Q(0)]*(len(a)-1);b[-1]=a[-1]
    for i in range(len(b)-2,-1,-1):b[i]=a[i+1]+r*b[i+1]
    assert a[0]+b[0]*r==0
    return trimmed(b)


def roots_open_unit(p):
    if not p:return None
    while len(p)>1 and not peval(p,Q(0)):p=quotient_linear(p,Q(0))
    while len(p)>1 and not peval(p,Q(1)):p=quotient_linear(p,Q(1))
    if len(p)<=1:return 0
    trail=[p,derivative(p)]
    while trail[-1]:
        r=[-x for x in rem(trail[-2],trail[-1])]
        if not r:break
        trail.append(r)
    def v(t):
        signs=[sign(peval(q,t)) for q in trail];nz=[s for s in signs if s]
        return sum(a!=b for a,b in zip(nz,nz[1:]))
    n=v(Q(0))-v(Q(1))
    assert 0<=n<len(p)
    return n


def test_native_membership(s,v,targets):
    arrays,points=s
    U,V=arrays
    p,nu,k,original,extended=U
    _,nv,_,_,_=V
    start, W0=ns['boor_coeff'](V,v)
    assert (start,W0)==ns['independent_basis'](V,v)
    contracted=[]
    for u in range(nu):
        contracted.append(tuple(sum(w*points[u*nv+a][j] for a,w in enumerate(W0,start)) for j in range(4)))
    assert all(c[3]>0 for c in contracted)
    bounds=(k[p],k[nu]);common=(max(bounds[0],original[0],extended[0]),min(bounds[1],original[1],extended[1]))
    basis=(p,nu,k,bounds,bounds); whole=((basis,V),points)
    def linear(t,coeff):
        offset,w=ns['boor_coeff'](basis,t)
        assert (offset,w)==ns['independent_basis'](basis,t)
        return sum(x*coeff[j] for j,x in enumerate(w,offset))
    out=[]
    for i,pt in enumerate(targets):
        assert pt is not None and len(pt)==3
        xyz=tuple(num(bytes.fromhex(b)) for b in pt)
        assert all(x is not None for x in xyz)
        coefficients_xyz=[tuple(h[j]-h[3]*x for h in contracted) for j,x in enumerate(xyz)]
        domains=[]
        for label,(u0,u1) in [('native',bounds),('commonTyped',common)]:
            cells=[]; points_at_knots=set()
            for t in range(p,nu):
                a,b=max(k[t],u0),min(k[t+1],u1)
                if not a<b:continue
                points_at_knots.update([a,b])
                cs=[coefficients(lambda q:linear(q,C),p,a,b) for C in coefficients_xyz]
                poly=[power(c) for c in cs]
                for q in [Q(1,3),Q(2,5),Q(3,4)]:
                    u=a+(b-a)*q
                    z=ns['direct_homogeneous'](whole,u,v)
                    w=linear(u,tuple(h[3] for h in contracted))
                    assert w>0 and tuple(peval(h,q)/w for h in poly)==tuple(a-b for a,b in zip(z,xyz))
                g=gcd(gcd(*poly[:2]),poly[2])
                roots=roots_open_unit(g)
                cells.append({'span':t,'coordinatePolynomialDegrees':[len(h)-1 for h in poly],
                              'constantSideWitness':[j for j,c in enumerate(cs) if all(y>0 for y in c) or all(y<0 for y in c)],
                              'commonPolynomialDegree':len(g)-1,'openCommonRoots':roots})
            exact_at=[]
            for at in sorted(points_at_knots):
                z=ns['direct_homogeneous'](whole,at,v)
                assert z==ns['evaluate'](whole,at,v,alternate=True)
                if z==xyz:exact_at.append(sorted(points_at_knots).index(at))
            roots=None if any(c['openCommonRoots'] is None for c in cells) else sum(c['openCommonRoots'] for c in cells)
            domains.append({'domain':label,'cells':cells,'knotAndBoundariesChecked':len(points_at_knots),
                            'exactKnotOrdinalMatches':exact_at,'exactOpenCommonRoots':roots,
                            'ownsPointAnywhere':bool(exact_at) or roots is None or roots>0})
        out.append({'FINSign':['negative','positive'][i],'domains':domains})
    return out

out=[]
for j in json.load(sys.stdin):
    error,s=ns['make_shape'](j['shape'])
    assert not error
    u,v=map(lambda x:num(bytes.fromhex(x)),j['uv'])
    point=ns['evaluate'](s,u,v)
    assert point==ns['direct_homogeneous'](s,u,v)==ns['evaluate'](s,u,v,alternate=True)
    raw=[bytes.fromhex(x) for x in j['xyz']]
    assert point!=tuple(map(num,raw)) and ns['rounded'](point,raw)
    assert all(ns['rounding_cell'](x,b) for x,b in zip(point,raw))
    o,n=([num(bytes.fromhex(x)) for x in j[k]] for k in ['origin','normal'])
    assert any(n)
    r=dot(tuple(x-y for x,y in zip(point,o)),n)
    sg=sign(r)
    if r:
        a=abs(r);p=a.numerator.bit_length()-a.denominator.bit_length();p-=a<Q(2)**p
        assert Q(2)**p<=a<Q(2)**(p+1);band=[p,p+1]
    else:band=None
    def match(w):
        return w is not None and tuple(num(bytes.fromhex(x)) for x in w)==point
    endpoints=[i for i,v in enumerate(j['fin']) if match(v)]
    limits=[[i,k] for i,row in enumerate(j['limit']) for k,v in enumerate(row) if match(v)]
    axes=[contract(s,(u,v),o,n,i) for i in range(2)] if not sg else []
    ends=[]
    if not sg:
        assert next(a for a in axes if a['fixedAxis']=='V')['wholeNativeInterval']
        ax,ctrl=s; degree,nu,knots,original,extended=ax[0]
        native=(knots[degree],knots[nu])
        typed=(max(native[0],original[0],extended[0]),min(native[1],original[1],extended[1]))
        basis=(degree,nu,knots,native,native)
        expanded=((basis,ax[1]),ctrl)
        qfin=[tuple(num(bytes.fromhex(b)) for b in w) if w is not None else None for w in j['fin']]
        qlims=[[tuple(num(bytes.fromhex(b)) for b in w) for w in row] for row in j['limit']]
        for label,bounds in [('native',native),('commonTyped',typed)]:
            points=[ns['direct_homogeneous'](expanded,x,v) for x in bounds]
            assert all(point==ns['evaluate'](expanded,x,v,alternate=True) and dot(tuple(y-z for y,z in zip(point,o)),n)==0
                       for x,point in zip(bounds,points))
            fin=[[j for j,x in enumerate(qfin) if x==point] for point in points]
            limit=[[[i,j] for i,row in enumerate(qlims) for j,x in enumerate(row) if x==point] for point in points]
            ends.append({'domain':label,'unchangedNativeBounds':bounds==native,'distinctEndpoints':points[0]!=points[1],
                         'FINPointMatchesLowHigh':fin,'LIMITPointMatchesLowHigh':limit,
                         'directBothFIN':fin==[[0],[1]],'reverseBothFIN':fin==[[1],[0]],
                         'commonOwnedPointGuard':all(x is not None for x in qfin),
                         'everyEndpointOnPeerPlane':True})
    membership=test_native_membership(s,v,j['fin']) if j['edge']==5848 and not sg else []
    out.append({'sign':sg,'isoFINMembership':membership,'exactFINPointMatches':endpoints,'exactLimitPointMatches':limits,
                'unnormalizedDotPowerOfTwoBand':band,
                'roundedXYZBitsEqual':True,'unroundedXYZNotEqual':True,'isoAxes':axes,'isoEndpointComparisons':ends})
print(json.dumps(out,separators=(',',':')))
