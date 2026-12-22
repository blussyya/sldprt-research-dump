from pathlib import Path
from functools import cache
import json
import math
import sys
S=Path(sys.argv[1])
p=S/'EXP2192/check.py';s=p.read_text()
exec(compile(s[:s.index("exec(compile(Path(__file__)")],str(p),'exec'),globals())
D=Path(sys.argv[2]).parent
p=S/'EXP2268/check.py';s=p.read_text()
exec(compile(s[s.index('NULL='):s.index('def perturb')],str(p),'exec'),globals())
prior=json.loads((D/'prior.json').read_bytes())
prev=json.loads((D/'prior-e2306.json').read_bytes())
expected={(r['h'],r['edge'],r['fin']):r for r in prior if (r['h'],r['edge'],r['fin'])==(prev['h'],prev['edge'],prev['fin'])}
assert len(expected)==1

def jets(axis,x,forced=None):
    p,n,K,_,_=axis
    for cell in range(p,n):
        if not K[cell]<K[cell+1]:continue
        if (not K[cell]<=x<=K[cell+1]) if forced is None else cell!=forced:continue
        @cache
        def N(i,d,j):
            if d==0:return Q(j==0 and i==cell)
            a,b=K[i+d]-K[i],K[i+d+1]-K[i+1]
            if j:
                return (d*N(i,d-1,0)/a if a else 0)-(d*N(i+1,d-1,0)/b if b else 0)
            return ((x-K[i])*N(i,d-1,0)/a if a else 0)+((K[i+d+1]-x)*N(i+1,d-1,0)/b if b else 0)
        M=tuple(tuple(N(i,p,j) for i in range(n)) for j in (0,1))
        assert sum(M[0])==1 and sum(M[1])==0
        yield M

def tensor(G,u,v):
    (A,B),C=G
    def contract(U,V):
        return tuple(sum(U[i]*V[j]*C[i*B[1]+j][k] for i in range(A[1]) for j in range(B[1]) if U[i] and V[j]) for k in range(4))
    seen=[]
    for X in jets(A,u):
        for Y in jets(B,v):
            H=contract(X[0],Y[0]);U=contract(X[1],Y[0]);V=contract(X[0],Y[1])
            w=H[3];assert w>0
            P=tuple(t/w for t in H[:3])
            du=tuple((a-b*U[3])/w for a,b in zip(U,P))
            dv=tuple((a-b*V[3])/w for a,b in zip(V,P))
            seen.append((P,du,dv))
    if not seen or not all(v==seen[0] for v in seen):
        return None,len(seen),'one-sided surface position or derivative differs'
    assert seen[0][0]==eval_grid(G,u,v)==eval_grid(G,u,v,alternate=True)==direct(G,u,v)
    return seen[0],len(seen),None

def de_boor_jet(axis,x,cell):
    p,n,K,_,_=axis
    nodes=[[tuple(Q(i==j) for i in range(p+1)),(Q(0),)*(p+1)] for j in range(p+1)]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=cell-p+j
            w=K[i+p+1-r]-K[i]
            assert w>0
            k=(x-K[i])/w
            L,D=nodes[j-1];R,E=nodes[j]
            nodes[j]=(tuple((1-k)*a+k*b for a,b in zip(L,R)),
                      tuple((1-k)*a+k*b+(y-x)/w for a,b,x,y in zip(D,E,L,R)))
    return tuple((Q(0),)*(cell-p)+row+(Q(0),)*(n-1-cell) for row in nodes[p])

def forced_tensor(G,u,v,cell):
    (A,B),C=G
    def contract(U,V):
        return tuple(sum(U[i]*V[j]*C[i*B[1]+j][k] for i in range(A[1]) for j in range(B[1]) if U[i] and V[j]) for k in range(4))
    Y,=jets(B,v,cell)
    assert Y==de_boor_jet(B,v,cell)
    p,n,K,_,_=A
    ids=[i for i in range(p,n) if K[i]<K[i+1] and K[i]<=u<=K[i+1]]
    JU=list(jets(A,u))
    assert JU==[de_boor_jet(A,u,i) for i in ids]
    seen=[]
    for X in JU:
        H=contract(X[0],Y[0]);U=contract(X[1],Y[0]);V=contract(X[0],Y[1])
        w=H[3]
        if w<=0:return None,len(JU),'nonpositive extrapolated homogeneous weight'
        P=tuple(t/w for t in H[:3])
        du=tuple((a-b*U[3])/w for a,b in zip(U,P))
        dv=tuple((a-b*V[3])/w for a,b in zip(V,P))
        seen.append((P,du,dv))
    if not seen or not all(v==seen[0] for v in seen):
        return None,len(seen),'one-sided U position or derivative differs'
    return seen[0],len(seen),None

def rounding_cell(w):
    x=struct.unpack('>d',w)[0];v=Q(x)
    if x==0:
        l,h=(Q(-1,2**1075),Q(0)) if w[0]&128 else (Q(0),Q(1,2**1075))
    else:l,h=((v+Q(math.nextafter(x,dir0)))/2 for dir0 in (-math.inf,math.inf))
    return l,h,(w[-1]&1)==0

def scaled_cmp(k,m,x):
    if cmp(k)!=cmp(x):return cmp(cmp(k),cmp(x))
    return cmp(k)*cmp(k*k,x*x*m)

def do_offset(q,sgn,offset,P,TrimBits=None,precision=None):
    X,U,V=q;N=cross(U,V);M=inner(N,N)
    if not M:return {'status':'zero basis normal'}
    A,B=sqrt_iv(M)
    d=tuple(sgn*offset*t for t in N)
    out=[]
    for index,Y in enumerate(P):
        dd=tuple(y-x for y,x in zip(Y,X))
        exact=all((a==b==0) or a*b>0 and a*a*M==b*b for a,b in zip(dd,d))
        ds=[]
        for a,b in zip(dd,d):
            l,h=sorted((b/A-a,b/B-a))
            ds.append((Q(0) if l<=0<=h else min(l*l,h*h),max(l*l,h*h)))
        L=sum(a for a,b in ds);H=sum(b for a,b in ds)
        assert not exact or L==0
        lo=isqrt(L.numerator*10**36//L.denominator);hi=isqrt(H.numerator*10**36//H.denominator)+1
        assert Q(lo*lo,10**36)<=L<=H<Q(hi*hi,10**36)
        row=dict(distanceAttometresOutward=[lo,hi],exact=exact,status='exact' if exact else 'strictMiss' if L else 'boxContainsComparisonPoint',
            distanceLowerMetresBin=floorbin(L) if L else None,distanceUpperMetresBinExclusive=(floorbin(H)+1) if H else None)
        if index==0 and TrimBits:
            cells=[]
            for x,k,w in zip(X,d,TrimBits):
                l,h,even=rounding_cell(w)
                a,b=scaled_cmp(k,M,l-x),scaled_cmp(k,M,h-x)
                cells.append('below' if a<0 else 'above' if b>0 else 'excludedOddMidpoint'
                    if (a==0 or b==0) and not even else 'compatible')
            row['savedTrimRoundingCells']=cells
            row['allSavedTrimWordsCompatible']=all(z=='compatible' for z in cells)
        if index==1 and precision:
            row['pointDistanceVsPrecision']={}
            for k,p in precision.items():
                if p['state']!='positive':continue
                w=Q(struct.unpack('>d',bytes.fromhex(p['word']))[0])
                row['pointDistanceVsPrecision'][k]='below' if H<w*w else 'above' if L>w*w else 'inconclusive'
        out.append(row)
    return {'status':'evaluated','comparisons':out}

out=[]
for r in json.load(sys.stdin):
    for b in r['uses']:
        key=(r['h'],b.get('edge'),b.get('fin'))
        if key not in expected:continue
        old=expected.pop(key);g=b['input'];z=b['carrier']
        assert old['frame']==r['expanded'] and old['carrier']['basis']==z['basis'] and old['carrier']['offsetWord']==z['offsetWord']
        assert z['basisOwner']==[b['body'],'BODY'] and z['basisSense']==z['offsetSense']
        f=dict(h=r['h'],code=r['code'],frame=r['expanded'],edge=b['edge'],fin=b['fin'],face=b['face'],
            offsetSurface=z['offsetSurface'],basis=z['basis'],basisSense=z['basisSense'],offsetWord=z['offsetWord'],
            pointIds=b['pointIds'],degree=g['uv']['d'],rational=g['uv']['rational'])
        out.append(f)
        paxis,_=logical_axis(dict(g['uv'],degree=g['uv']['d'],nVerts=g['uv']['n'],mults=g['uv']['mult']))
        gs=[logical_axis(v) for v in g['grid']['axis']]
        if not paxis or not all(a is not None for a,_ in gs):
            f['status']='literal pcurve or basis knot counts withheld'
            continue
        err,G=shape(dict(g['grid'],axis=[a for a,_ in gs]))
        if G is None:f['status']=err;continue
        uv=g['uv']|dict(knots=paxis['knots'],mult=paxis['mults'])
        L,E=curve(uv)
        t=[F(x)[0] for x in g['par']]
        if not all(v is not None for v in t) or not L[3][0]<=min(t)<max(t)<=L[3][1]:
            f['status']='stored finite pcurve domain withheld';continue
        spans=sorted({*t,*[k for k in L[2] if min(t)<k<max(t)]})
        if g['uv']['rational'] or not 1<=L[0]<=2:
            f['status']='polynomial UV interval guard withheld';continue
        # On each affine or quadratic span a possible interior extremum is exact rational.
        U=[]
        for a,b0 in zip(spans,spans[1:]):
            d=L[0]; K=L[2]; n=L[1]
            assert all(K.count(k)<=d for k in (a,b0) if K[d]<k<K[n])
            A,M,B=[E(q) for q in (a,(a+b0)/2,b0)]
            U.extend([A,B])
            for i in range(2):
                y0,ym,y1=A[i],M[i],B[i]
                v=2*(y1+y0-2*ym);w=y1-y0-v
                if not v:continue
                t0=-w/(2*v)
                if 0<t0<1:
                    X=E(a+(b0-a)*t0)
                    assert X[i]==y0+w*t0+v*t0*t0
                    U.append(X)
        (A,B),_=G
        ai,an,AK,AO,AE=A;bi,bn,BK,BO,BE=B
        i=next(i for i in range(bi,bn) if BK[i]<BK[i+1])
        ulo,uhi=min(x[0] for x in U),max(x[0] for x in U)
        vlo,vhi=min(x[1] for x in U),max(x[1] for x in U)
        f['firstVCell']=i
        f['uAllNativeDomains']=max(AK[ai],AO[0],AE[0])<=ulo<=uhi<=min(AK[an],AO[1],AE[1])
        f['vEntireInExtendedAndBelowFirstSpanUpper']=BE[0]<=vlo<=vhi<=min(BE[1],BK[i+1])
        f['vEndRegion']=['below canonical' if E(a)[1]<BK[bi] else 'in first canonical span' if E(a)[1]<=BK[i+1] else 'beyond first span' for a in t]
        f['vOriginalEntireInterval']=BO[0]<=vlo<=vhi<=BO[1]
        f['fullIntervalInsideSavedExtendedV']=BE[0]<=vlo<=vhi<=BE[1]
        f['fullIntervalOneFirstVPolynomialAdmitted']=f['vEntireInExtendedAndBelowFirstSpanUpper']
        if not f['uAllNativeDomains'] or not f['fullIntervalInsideSavedExtendedV']:
            f['status']='mixed first-span/ordinary-cell diagnostic withheld by native UV guard';continue
        assert not f['fullIntervalOneFirstVPolynomialAdmitted'] and E(t[0])[1]<BK[bi]
        f['piecewiseHypothesisOnly']='first-span continuation below canonical V; native evaluator where canonical and original agree'
        # An inside-cell witness checks the forced homogeneous polynomial against the native basis.
        u=(ulo+uhi)/2;v=(BK[i]+BK[i+1])/2
        h0,_,why=forced_tensor(G,u,v,i)
        h1,_,why1=tensor(G,u,v)
        assert not why and not why1 and h0==h1
        f['forcedPolynomialMatchesCanonicalInteriorValueAndJets']=True
        f['finitePcurveDomainInsideExtended']=True
        f['nativePrecision']=g['precision']
        f['status']='mixed extension and canonical endpoint diagnostics'
        d0,=F(z['offsetWord']); sign={'-':-1,'+':1}[z['basisSense']]
        assert d0
        T=list(map(F,g['trim'])); V=list(map(F,g['fin']))
        f['endpoints']=[]
        for j,a in enumerate(t):
            UV=E(a)
            if UV[1]<BK[bi]:
                x,m,why=forced_tensor(G,*UV,i)
                method='hypothetical below-canonical first V polynomial'
            elif max(BK[bi],BO[0],BE[0])<=UV[1]<=min(BK[bn],BO[1],BE[1]):
                x,m,why=tensor(G,*UV)
                method='ordinary canonical and original domains'
            else:x,m,why,method=None,0,'other V domain refused','withheld'
            rr=dict(endpoint=j,oneSidedCellAlternatives=m,method=method)
            f['endpoints'].append(rr)
            if why:rr['status']=why;continue
            rr['ownSense']=do_offset(x,sign,d0,[T[j],V[j],T[1-j],V[1-j]],bits(g['trim'][j]),
                {'edge':g['precision']['edge'],'vertex':g['precision']['vertex'][j]})
            rr['wrongSign']=do_offset(x,-sign,d0,[T[j],V[j]])
            if UV[1]<BK[bi]:
                p0,_,why0=forced_tensor(G,UV[0],BK[bi],i)
                if not why0:rr['clampedVNegativeControl']=do_offset(p0,sign,d0,[T[j],V[j]])
assert not expected and len(out)==1
print(json.dumps(out,sort_keys=True,separators=(',',':')))
