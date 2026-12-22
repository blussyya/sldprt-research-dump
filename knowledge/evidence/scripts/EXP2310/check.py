from pathlib import Path
from functools import cache
from hashlib import sha256
from math import inf,nextafter,isqrt
import json,sys

S=Path(sys.argv[1])
p=S/'EXP2192/check.py';t=p.read_text()
exec(compile(t[:t.index('exec(compile(Path(__file__)')],str(p),'exec'),globals())
p=S/'EXP2268/check.py';t=p.read_text()
exec(compile(t[t.index('NULL='):t.index('def perturb')],str(p),'exec'),globals())
expected={(r['h'],r['edge']):r for r in json.loads(Path(sys.argv[2]).read_bytes())['selected']}
assert sorted(k[1] for k in expected)==[3030,3150]
P1=(S/'EXP2301/proof.json').read_bytes()
assert sha256(P1).hexdigest()=='0bc8e12291e77001af743a7b1df0c1eb8b077150d9efaaea63e36044bdb3ffdc'
points={(r['h'],u['edge'],u['fin']):u['pointIds'] for r in json.loads(P1)['rows'] for u in r['uses'] if u.get('member')==1}

def section_model(s):
    a,meta=logical_axis(s)
    if a is None:return None
    d,n=a['degree'],a['nVerts']
    values=list(map(num,bits(s['c'])))
    if s['dim']!=3+int(s['rational']) or len(values)!=n*s['dim'] or any(x is None for x in values):
        return None
    k=list(map(num,bits(a['knots'])))
    if any(b<=a for a,b in zip(k,k[1:])):return None
    K=tuple(q for q,m in zip(k,a['mults']) for _ in range(m))
    P=[tuple(values[j:j+s['dim']])+(() if s['rational'] else (Q(1),))
       for j in range(0,len(values),s['dim'])]
    if not K[d]<K[n] or min(x[3] for x in P)<=0:return None
    return (d,n,K,(K[d],K[n]),(K[d],K[n])),P,meta

def de_boor(axis,P,u):
    d,n,K,_,_=axis
    if d==0:
        j=next((i for i in range(n) if K[i]<=u<K[i+1]),n-1)
        assert K[j]<=u<=K[j+1] and K[j]<K[j+1]
        return P[j]
    j,_=boor(axis,u);j+=d
    W=[list(x) for x in P[j-d:j+1]]
    for r in range(1,d+1):
        for i in range(d,r-1,-1):
            k=j-d+i
            t=(u-K[k])/(K[k+d+1-r]-K[k])
            W[i]=[x+t*(y-x) for x,y in zip(W[i-1],W[i])]
    return tuple(W[-1])

def jet(M,u):
    axis,P,_=M;d,n,K,domain,_=axis
    H=[]
    for j in range(d,n):
        if not K[j]<K[j+1] or not K[j]<=u<=K[j+1]:continue
        @cache
        def N(i,k):
            if k==0:return Q(i==j)
            l=K[i+k]-K[i];r=K[i+k+1]-K[i+1]
            return ((u-K[i])*N(i,k-1)/l if l else 0)+((K[i+k+1]-u)*N(i+1,k-1)/r if r else 0)
        ob=[N(i,d) for i in range(j-d,j+1)]
        db=[]
        for i in range(j-d,j+1):
            l=K[i+d]-K[i];r=K[i+d+1]-K[i+1]
            db.append((d*N(i,d-1)/l if l else 0)-(d*N(i+1,d-1)/r if r else 0))
        assert sum(ob)==1 and sum(db)==0
        H.append(tuple(tuple(sum(P[i][v]*w for i,w in enumerate(W,j-d)) for v in range(4)) for W in (ob,db)))
    if not H or any(x!=H[0] for x in H):return None,len(H)
    C,D=H[0]
    assert C==de_boor(axis,P,u)
    E=[tuple(d*(b-a)/(K[j+d+1]-K[j+1]) for a,b in zip(P[j],P[j+1])) if K[j+d+1]>K[j+1] else (Q(0),)*4 for j in range(n-1)]
    assert D==de_boor((d-1,n-1,K[1:-1],domain,domain),E,u)
    X=tuple(t/C[3] for t in C[:3])
    V=tuple((t-x*D[3])/C[3] for t,x in zip(D,X))
    return (X,V),len(H)

def uv_extent(seed,uv,L):
    d,n,K,_,_=L
    q=sorted({*seed,*[k for k in K if min(seed)<k<max(seed)]})
    if d not in (1,2) or any(K.count(k)>d for k in set(K) if K[d]<k<K[n] and min(seed)<=k<=max(seed)):
        return None
    out=[]
    for a,b in zip(q,q[1:]):
        X,M,Y=[uv(t) for t in (a,(a+b)/2,b)]
        out.extend([X,Y])
        for j in range(2):
            z=2*(X[j]+Y[j]-2*M[j]);l=Y[j]-X[j]-z
            if z and 0<-l/(2*z)<1:
                f=-l/(2*z);new=uv(a+(b-a)*f)
                assert new[j]==X[j]+l*f+z*f*f;out.append(new)
    return min(q[0] for q in out),max(q[0] for q in out)

def rounding(w):
    v=struct.unpack('>d',w)[0];x=Q(v)
    if v==0:
        lo,hi=(Q(-1,2**1075),Q(0)) if w[0]&128 else (Q(0),Q(1,2**1075))
    else:
        lo,hi=((x+Q(nextafter(v,d)))/2 for d in (-inf,inf))
    return lo,hi,(w[-1]&1)==0


def add(x,y):
    return x[0]+y[0],x[1]+y[1]

def neg(x):
    return -x[1],-x[0]

def mul(x,y):
    z=[a*b for a in x for b in y]
    return min(z),max(z)

def pt(x):
    return x,x

def sq(x):
    a,b=x
    return (Q(0) if a<=0<=b else min(a*a,b*b)),max(a*a,b*b)

def sqrt_bounds(x):
    scale=1<<192
    z=isqrt((x.numerator*scale*scale)//x.denominator)
    a,b=Q(z,scale),Q(z+1,scale)
    assert a*a<=x<b*b
    return a,b

def enclosure(X,V,v,D,offset):
    N=[add(mul(pt(V[j]),D[k]),neg(mul(pt(V[k]),D[j])))
       for j,k in [(1,2),(2,0),(0,1)]]
    z=[sq(x) for x in N]
    lo,hi=sqrt_bounds(sum(x[0] for x in z))[0],sqrt_bounds(sum(x[1] for x in z))[1]
    if not 0<lo:return None
    return [add(add(pt(x),mul(pt(v),d)),mul(mul(pt(offset),n),(1/hi,1/lo)))
            for x,d,n in zip(X,D,N)]

def separation(pred,target):
    g=[max(Q(0),a-d,c-b) for (a,b),(c,d) in zip(pred,target)]
    # This is one coordinate gap, not a best-fit distance.
    m=max(g)
    return dict(excluded=bool(m),separatedAxes=sum(bool(x) for x in g),
                maxAxisLowerGapBinaryBin=floorbin(m*m) if m else None)

out=[]
for f in json.load(sys.stdin):
    for u in f['uses']:
        k=(f['h'],u.get('edge'))
        if k not in expected:continue
        p=expected.pop(k);s=u['input'];t=s['swept'];C=u['carrier']
        assert (f['expanded'],u['fin'],u['face'],u['pointIds'])==(p['frame'],p['fin'],p['face'],points[f['h'],u['edge'],u['fin']])
        assert all(C[k]==v for k,v in p['carrier'].items() if k!='endpointVerdict')
        assert C['basisSense']==C['offsetSense'] and C['basisOwner']==[u['body'],'BODY']
        d=F(t['direction']);R=dict(h=f['h'],code=f['code'],frame=f['expanded'],edge=u['edge'],fin=u['fin'],
            face=u['face'],section=t['section'],basis=C['basis'],offset=C['offsetSurface'],basisSense=C['basisSense'],
            sectionSense=t['sectionSense'],faceSense=C['faceSense'],nativePrecision=s['precision'],
            unitSweep=inner(d,d)==1,sweepScaleUsed=False)
        out.append(R)
        e=inner(d,d)-1
        R['squaredSweepNormMinusOneSign']=cmp(e)
        R['squaredSweepNormDefectMagnitudeBinaryBin']=floorbin(e*e) if e else None
        boxes=[rounding(w)[:2] for w in bits(t['direction'])]
        lo=sum(Q(0) if a<=0<=b else min(a*a,b*b) for a,b in boxes)
        hi=sum(max(a*a,b*b) for a,b in boxes)
        R['closedSignedSweepCellsUnitNorm']={'squaredNormBoundarySigns':[cmp(lo,1),cmp(hi,1)],
            'unitExcluded':not lo<=1<=hi,'unitStrictlyBetweenExtrema':lo<1<hi}

        section=section_model(t['data'])
        if section is None:R['status']='section native knot/control guard';continue
        R['sectionShape']=section[2]
        g=s['uv']
        q,meta=logical_axis(dict(g,degree=g['d'],nVerts=g['n'],mults=g['mult']))
        if q is None:R['status']='saved UV logical knot guard';continue
        R['pcurveShape']=meta
        if g['rational']:R['status']='nonpolynomial UV occupancy withheld';continue
        A,V=curve(dict(g,knots=q['knots'],mult=q['mults']))
        T=[F(x)[0] for x in s['par']]
        if any(x is None for x in T) or not A[3][0]<=min(T)<max(T)<=A[3][1]:
            R['status']='stored UV parameter interval withheld';continue
        I=uv_extent(T,V,A)
        if I is None or not section[0][3][0]<=I[0]<=I[1]<=section[0][3][1]:
            R['status']='occupied section U outside or not proved canonical';continue
        R['occupiedSectionUCanonical']=True
        R['sidedCanonicalEndpoints']=[]
        for p0 in T:
            uu,v=V(p0)
            J,n0=jet(section,uu)
            R['sidedCanonicalEndpoints'].append(dict(sidedAlternatives=n0,positionAndDerivativeAgree=J is not None,
                sectionDerivativeNonzero=bool(J and inner(J[1],J[1])>0),
                literalCrossWithSweepNonzero=bool(J and inner(cross(J[1],d),cross(J[1],d))>0)))
        assert not R['unitSweep']
        off,=F(C['offsetWord'])
        assert off is not None
        sign={'+':1,'-':-1}[C['basisSense']]
        trim=[[rounding(w)[:2] for w in bits(row)] for row in s['trim']]
        fin=[[pt(x) for x in F(row)] for row in s['fin']]
        R['sweepCellEnclosures']=[]
        for j,p0 in enumerate(T):
            uu,v=V(p0)
            J,_=jet(section,uu)
            assert J is not None
            x,z=J
            assert all(a<=b<=c for (a,c),b in zip(boxes,d))
            B=enclosure(x,z,v,boxes,sign*off)
            opp=enclosure(x,z,v,boxes,-sign*off)
            center=enclosure(x,z,v,list(map(pt,d)),sign*off)
            assert B is not None and opp is not None and center is not None
            assert all(a<=c<=e<=b for (a,b),(c,e) in zip(B,center))
            R['sweepCellEnclosures'].append(dict(
                ownTrimCell=separation(B,trim[j]),ownFinPoint=separation(B,fin[j]),
                reversedTrimCell=separation(B,trim[1-j]),reversedFinPoint=separation(B,fin[1-j]),
                reversedSenseTrimCell=separation(opp,trim[j]),reversedSenseFinPoint=separation(opp,fin[j])))

        R['status']='literal sweep direction is nonunit; no offset evaluation'
assert not expected and len(out)==2
print(json.dumps(sorted(out,key=lambda r:r['edge']),sort_keys=True,separators=(',',':')))
