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
controls={(r['h'],r['edge'],r['fin']) for r in json.loads((D/'prior-e2306.json').read_bytes())}
expected={(r['h'],r['edge'],r['fin']):r for r in prior if r['carrier']['basisKind']=='B_SURFACE'}
assert len(expected)==9 and controls<=set(expected)

def jets(axis,x):
    p,n,K,_,_=axis
    for cell in range(p,n):
        if not K[cell]<K[cell+1] or not K[cell]<=x<=K[cell+1]:continue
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
            pointIds=b['pointIds'],priorNumericControl=key in controls,verticesWord=g['precision']['vertex'],edgeWord=g['precision']['edge'],degree=g['uv']['d'],rational=g['uv']['rational'])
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
        refuses=[]
        for i,(k,n,K,O,D0) in enumerate(G[0]):
            lo=min(p[i] for p in U);hi=max(p[i] for p in U)
            for name,d0 in (('canonical',[K[k],K[n]]),('original',O),('extended',D0)):
                if lo<d0[0] or hi>d0[1]:
                    refuses.append(dict(axis='uv'[i],domain=name,below=lo<d0[0],above=hi>d0[1]))
        f['intervalDomainRefusals']=refuses
        f['endpointDomainRefusals']=[]
        for e0 in t:
            x=E(e0);q=[]
            for i,(k,n,K,O,D0) in enumerate(G[0]):
                for name,d1 in (('canonical',[K[k],K[n]]),('original',O),('extended',D0)):
                    if x[i]<d1[0] or x[i]>d1[1]:
                        q.append(dict(axis='uv'[i],domain=name,side='below' if x[i]<d1[0] else 'above'))
            f['endpointDomainRefusals'].append(q)
        if refuses:
            f['status']='occupied UV outside native domains';continue
        f['finitePcurveDomainAdmitted']=True
        f['nativePrecision']=g['precision']
        f['status']='endpoint normal check'
        d0,=F(z['offsetWord']); sign={'-':-1,'+':1}[z['basisSense']]
        assert d0
        T=list(map(F,g['trim'])); V=list(map(F,g['fin']))
        f['endpoints']=[]
        for j,a in enumerate(t):
            UV=E(a)
            x,m,why=tensor(G,*UV)
            rr=dict(endpoint=j,oneSidedCellAlternatives=m)
            f['endpoints'].append(rr)
            if why:rr['status']=why;continue
            rr['ownSense']=do_offset(x,sign,d0,[T[j],V[j],T[1-j],V[1-j]],bits(g['trim'][j]),
                {'edge':g['precision']['edge'],'vertex':g['precision']['vertex'][j]})
            rr['wrongSign']=do_offset(x,-sign,d0,[T[j],V[j]])
assert not expected and len(out)==9
by={(r['h'],r['edge'],r['fin']):r for r in out}
pr=json.loads((D/'prior-e2306.json').read_bytes())
for r in pr:
    y=by[r['h'],r['edge'],r['fin']]
    assert all(y[k]==r[k] for k in ('status','pointIds','offsetWord','basis','face'))
    assert y.get('endpoints')==r.get('endpoints')
coherent=[r['edge'] for r in out if r['intervalDomainRefusals'] and all(
    q['domain']!='extended' for q in r['intervalDomainRefusals'])]
assert coherent==[6941]
print(json.dumps(out,sort_keys=True,separators=(',',':')))
