from heapq import heappop,heappush


def product(a,b):
    m=len(a)-1
    n=len(b)-1
    return [sum(a[i]*b[k-i]*Q(comb(m,i)*comb(n,k-i),comb(m+n,k))
                for i in range(max(0,k-n),min(m,k)+1)) for k in range(m+n+1)]


def value(c,t):
    return sum(x*bernstein(len(c)-1,i,t) for i,x in enumerate(c))


def half(c):
    rows=[list(c)]
    while len(rows[-1])>1:
        a=rows[-1]
        rows.append([(x+y)/2 for x,y in zip(a,a[1:])])
    return [r[0] for r in rows],[r[-1] for r in reversed(rows)]


def ratio_bound(num,den):
    assert len(num)==len(den) and min(den)>0
    q=[a/b for a,b in zip(num,den)]
    return max(Q(0),min(q)),max(q)


def trace_distance(s,v,targets):
    axes,ctrl=s
    U,V=axes
    p,m,k,original,extended=U
    dv,nv,h,_,_=V
    assert p==3 and dv==1 and nv==2 and v in (h[1],h[2]) and h[0]==h[1]<h[2]==h[3]
    which=int(v==h[2])
    assert ns['independent_basis'](V,v)==(0,[Q(1-which),Q(which)])
    native=(k[p],k[m])
    common=(max(native[0],original[0],extended[0]),min(native[1],original[1],extended[1]))
    uu=(p,m,k,native,native)
    whole=((uu,V),ctrl)
    controls=ctrl[which::nv]
    assert len(controls)==m and all(c[3]>0 for c in controls)
    def homogeneous(u):
        i,w=ns['boor_coeff'](uu,u)
        assert (i,w)==ns['independent_basis'](uu,u)
        return tuple(sum(a*controls[j][d] for j,a in enumerate(w,i)) for d in range(4))
    def band(x):
        assert x>0
        p=x.numerator.bit_length()-x.denominator.bit_length()
        p-=x<Q(2)**p
        assert Q(2)**p<=x<Q(2)**(p+1)
        return p
    def sqrt_decimal_bounds(a,b):
        from math import isqrt
        scale=10**27
        low=isqrt(a.numerator*scale**2//a.denominator)
        high=isqrt(b.numerator*scale**2//b.denominator)+1
        assert Q(low,scale)**2<=a<=b<Q(high,scale)**2
        return [str(low),str(high),-27]
    output=[]
    for idx,word in enumerate(targets):
        target=tuple(num(bytes.fromhex(x)) for x in word)
        assert len(target)==3 and all(x is not None for x in target)
        def at(u):
            xyz=ns['direct_homogeneous'](whole,u,v)
            assert xyz==ns['evaluate'](whole,u,v,alternate=True)
            return sum((x-y)**2 for x,y in zip(xyz,target))
        both=[]
        for label,(u0,u1) in [('native',native),('commonTyped',common)]:
            queue=[]
            bounds=set()
            source_cells=[]
            serial=0
            upper=None
            witness=None
            def sample(u,span=None,depth=None):
                nonlocal upper,witness
                d=at(u)
                if upper is None or d<upper:
                    upper=d;witness=(span,depth,u)
                return d
            def push(a,b,N,D,span,depth):
                nonlocal serial
                low,high=ratio_bound(N,D)
                mid=(a+b)/2
                d=sample(mid,span,depth)
                assert low<=d<=high and value(N,Q(1,2))/value(D,Q(1,2))==d
                serial+=1
                heappush(queue,(low,serial,a,b,N,D,span,depth))
            for i in range(p,m):
                a,b=max(k[i],u0),min(k[i+1],u1)
                if a>=b:continue
                source_cells.append(i);bounds.update([a,b])
                coeff=[coefficients(lambda t:homogeneous(t)[d],p,a,b) for d in range(4)]
                assert tuple(c[0] for c in coeff)==homogeneous(a)
                assert tuple(c[-1] for c in coeff)==homogeneous(b)
                W=coeff[3]
                N=[Q(0)]*(2*p+1)
                for d in range(3):
                    z=[a-q*target[d] for a,q in zip(coeff[d],W)]
                    N=[a+b for a,b in zip(N,product(z,z))]
                D=product(W,W)
                for t in (Q(1,7),Q(4,7),Q(6,7)):
                    assert value(N,t)/value(D,t)==at(a+(b-a)*t)
                push(a,b,N,D,i,0)
            assert queue and upper is not None
            knots=sorted(bounds)
            at_knots=[]
            for u in knots:at_knots.append(sample(u))
            knot_min=min(at_knots)
            splits=0
            while True:
                lower=min(queue[0][0],knot_min)
                if lower>0 and upper<=lower*(1+Q(1,2**20)):break
                assert splits<512
                low,_,a,b,N,D,span,depth=heappop(queue)
                left,right=half(N);wl,wr=half(D);c=(a+b)/2
                push(a,c,left,wl,span,depth+1)
                push(c,b,right,wr,span,depth+1)
                splits+=1
            assert 0<lower<=upper and at(witness[2])==upper
            low_exp=band(lower)//2
            high_exp=band(upper)//2
            assert Q(2)**(2*low_exp)<=lower<=upper<Q(2)**(2*(high_exp+1))
            both.append({'domain':label,'sourceSpans':source_cells,'literalBoundaryCount':len(knots),
                         'leafCount':len(queue),'splits':splits,'allHomogeneousCellEndpointsAgree':True,
                         'minDistanceOutwardDecimalMetres':sqrt_decimal_bounds(lower,upper),
                         'minDistancePowerTwoBinMetres':[low_exp,high_exp+1],
                         'allLeavesPositive':all(x[0]>0 for x in queue),
                         'ratioRelativeWidthAtMostPow2':-20,
                         'attainedWitness':{'span':witness[0],'subdivisionDepth':witness[1],
                                            'literalKnotOrdinal':knots.index(witness[2]) if witness[0] is None else None}})
        output.append({'FINSign':['negative','positive'][idx],'domains':both})
    return output
