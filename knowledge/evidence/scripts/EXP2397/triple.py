from fractions import Fraction as Q

def trim(f):
    r=list(map(Q,f))
    while r and r[-1]==0:r.pop()
    return r

def polyadd(a,b,sign=1):
    r=[Q(0)]*max(len(a),len(b))
    for i,x in enumerate(a):r[i]+=x
    for i,x in enumerate(b):r[i]+=sign*x
    return trim(r)

def scale(a,c):
    return trim([x*c for x in a])

def mult(a,b):
    r=[Q(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            r[i+j]+=x*y
    return trim(r)

def derivative(a):
    return [i*x for i,x in enumerate(a) if i]

def residue(a,b):
    r=a[:]
    assert b
    while len(r)>=len(b):
        j=len(r)-len(b)
        r=polyadd(r,[Q(0)]*j+scale(b,r[-1]/b[-1]),-1)
    return r

def value(a,x):
    r=Q(0)
    for v in reversed(a):r=r*x+v
    return r

def sequence(a):
    s=[a,derivative(a)]
    while s[-1]:
        z=scale(residue(s[-2],s[-1]),-1)
        s.append(z)
    return s[:-1]

def SG(a):return (a>0)-(a<0)

def variation(s,x,side):
    v=[]
    for a in s:
        n=0;d=a
        z=value(d,x)
        while not z and d:
            d=derivative(d);n+=1;z=value(d,x)
        if z:v.append(SG(z)*side**n)
    return sum(a!=b for a,b in zip(v,v[1:]))

def nroots(ss,a,b):
    return variation(ss,a,+1)-variation(ss,b,-1) if a<b else 0

def interval_div(a,b):
    assert b[0]>0
    v=[t/z for t in a for z in b]
    return min(v),max(v)

def check_plane(R,B,b,K,L,H,z,boxes,ops):
    clip,into,plus,minus,times,square=ops
    X,Y,Z=boxes
    if clip((z,z),Z) is None:
        return dict(status='plane coordinate excluded')
    sy=1 if Y[0]>0 else -1 if Y[1]<0 else 0
    den0=plus((R,R),X)
    if not sy or den0[0]<=0:return dict(status='one half-circle parameter not established')
    A=interval_div(times(Y,(sy,sy)),den0)
    z2=(H+z)**2
    den=[Q(1),Q(0),Q(1)]
    xc=[R,Q(0),-R]
    yc=[Q(0),2*sy*R]
    lateral=polyadd(scale(den,L),yc)
    radius=polyadd(scale(den,B+b*K),scale(xc,b))
    F=polyadd(polyadd(scale(mult(den,den),z2),mult(lateral,lateral)),mult(radius,radius),-1)
    if not F:return dict(status='identically zero carrier restriction not resolved')
    ss=sequence(F)
    n0=nroots(ss,*A)
    boundaries=[u for u in set(A) if not value(F,u)]
    tests={'below':'excluded','inside':'strict witness','pending':'withheld'}
    def check(box):
        q=square(box)
        U=interval_div(times((R,R),minus((Q(1),Q(1)),q)),plus((Q(1),Q(1)),q))
        V=interval_div(times((2*sy*R,2*sy*R),box),plus((Q(1),Q(1)),q))
        ra=plus((B+b*K,B+b*K),times((b,b),U))
        if clip(U,X) is None or clip(V,Y) is None or ra[1]<=0:
            return 'below'
        if into(U,X) and into(V,Y) and into((z,z),Z) and ra[0]>0:
            return 'inside'
        return 'pending'
    stats={k:0 for k in tests}
    for k in boundaries:stats[check((k,k))]+=1
    nodes=[(A,n0,0)] if n0 else []
    visited=0
    while nodes and visited<1023:
        (l,h),n,d=nodes.pop()
        visited+=1
        t=check((l,h))
        if t!='pending' or d>=100:
            stats[t]+=n
            continue
        m=(l+h)/2
        na=nroots(ss,l,m);nb=nroots(ss,m,h)
        mid=not value(F,m)
        assert na+nb+mid==n
        if mid:stats[check((m,m))]+=1
        if na:nodes.append(((l,m),na,d+1))
        if nb:nodes.append(((m,h),nb,d+1))
    assert n0+len(boundaries)==sum(stats.values())+sum(k for _,k,_ in nodes)
    state='strict triple-support witness' if stats['inside'] else 'withheld' if nodes or stats['pending'] else 'no triple-support point in closed cell'
    return dict(status=state,degree=len(F)-1,interiorRootCount=n0,endpointRootCount=len(boundaries),testedRoots=stats,visited=visited)

F=mult([-1,1],mult([-2,1],[-2,1]))
U=sequence(F)
assert nroots(U,0,3)==2 and nroots(U,1,2)==0 and nroots(U,1,3)==1
