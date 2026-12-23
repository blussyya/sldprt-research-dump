from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from math import comb
from pathlib import Path
import json
import struct
import sys

s=Path(sys.argv[1])
prior={(r['h'],r['edge'],r['fin']):r for r in json.load(open(sys.argv[2])) if r['edge'] in (3055,3287)}

def word(w):
    assert w!='c2bc928f996e0000'
    return Q(struct.unpack('>d',bytes.fromhex(w))[0])

def pack(w):
    return tuple(map(word,w['words']))

def mix(a,b,t):
    return tuple((1-t)*x+t*y for x,y in zip(a,b))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

@cache
def basis(K,p,i,t):
    @cache
    def b(j,n):
        if not n:return Q(i==j)
        lo,hi=K[j+n]-K[j],K[j+n+1]-K[j+1]
        return ((t-K[j])*b(j,n-1)/lo if lo else 0)+((K[j+n+1]-t)*b(j+1,n-1)/hi if hi else 0)
    terms=tuple(b(j,p) for j in range(i-p,i+1))
    assert sum(terms)==1 and min(terms)>=0
    return terms

def bern(n,func):
    a=[]
    for j in range(n+1):
        t=Q(j,n) if n else Q(0)
        a.append([Q(comb(n,k))*t**k*(1-t)**(n-k) for k in range(n+1)]+[func(t)])
    for j in range(n+1):
        row=next(k for k in range(j,n+1) if a[k][j])
        a[j],a[row]=a[row],a[j]
        d=a[j][j]
        a[j]=[x/d for x in a[j]]
        for k in range(n+1):
            if k==j:continue
            d=a[k][j]
            if d:a[k]=[x-d*y for x,y in zip(a[k],a[j])]
    c=[a[j][-1] for j in range(n+1)]
    for t in (Q(1,7),Q(3,11)):
        assert sum(comb(n,k)*t**k*(1-t)**(n-k)*v for k,v in enumerate(c))==func(t)
    return c

def add(a,b):
    return [x+y for x,y in zip(a+[Q(0)]*max(0,len(b)-len(a)),b+[Q(0)]*max(0,len(a)-len(b)))]
def scale(a,b):return [x*b for x in a]
def mul(a,b):
    c=[Q(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            c[i+j]+=x*y
    return c
def power(a):
    n=len(a)-1
    return [sum(a[j]*comb(n,i)*comb(i,j)*(-1)**(i-j) for j in range(i+1)) for i in range(n+1)]
def bern_from_power(a):
    n=len(a)-1
    return [sum(x*Q(comb(k,i),comb(n,i)) for i,x in enumerate(a[:k+1])) for k in range(n+1)]
def split(a):
    d=[a]
    while len(d[-1])>1:d.append([(x+y)/2 for x,y in zip(d[-1],d[-1][1:])])
    return [b[0] for b in d],[b[-1] for b in d[::-1]]
def cast(a,t):
    while len(a)>1:a=[(1-t)*x+t*y for x,y in zip(a,a[1:])]
    return a[0]
def bore(K,p,i,x,C):
    d=list(C)
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            k=i-p+j
            y,z=K[k],K[k+p-r+1]
            assert y<z
            t=scale(add(x,[-y]),1/(z-y))
            d[j]=add(mul(add([Q(1)],scale(t,-1)),d[j-1]),mul(t,d[j]))
    return d[-1]
def sign(x):return (x>0)-(x<0)
def power_floor(q):
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-(q<Q(2)**k)
def variation(c):
    s=[sign(x) for x in c if x]
    return sum(x!=y for x,y in zip(s,s[1:]))

def run(v,prev):
    assert v['actualHostIdentity'] and v['host']==prev['host'] and not v['rational'] and not v['periodic']
    inp=v['checkInput'];p=v['degree'];n=v['controls']
    words=list(map(word,inp['controls']));C=list(zip(words[::2],words[1::2]))
    uniq=list(map(word,inp['knots']));m=inp['multiplicity']
    assert len(uniq)==len(m)==v['declaredKnots'] and all(x<y for x,y in zip(uniq,uniq[1:]))
    K=tuple(x for x,c in zip(uniq,m) for _ in range(c))
    t0,t1=[word(x['word']) for x in v['parameters']]
    start,end=sorted((t0,t1))
    assert len(K)==n+p+1 and len(C)==n and K[p]<=start<end<=K[n]
    a=v['surfaceInput'];peer=a['peer'];assert peer['type']=='PLANE'
    assert not any(a['special']) and prev['surface']['id']==a['id'] and v['other']==peer['fin']
    axes=[]
    for d in a['axes']:
        u=pack(d['knots']);m=d['mults'];ps=d['degree'];ns=d['nVerts']
        assert d['periodic']==0 and len(u)==d['nKnots']==len(m) and all(0<x<=ps+1 for x in m)
        assert all(x<y for x,y in zip(u,u[1:]))
        H=tuple(k for k,w in zip(u,m) for _ in range(w))
        assert len(H)==ns+ps+1
        axes.append((H,ps,ns,pack(d['original']),pack(d['extended'])))
    A,pa,na,_,_=axes[0];B,pb,nb,_,_=axes[1]
    dim=a['dim'];win=a['rational'];grid=pack(a['grid'])
    assert dim==(4 if win else 3) and len(grid)==na*nb*dim
    wmin,wmax=(min(grid[3::4]),max(grid[3::4])) if win else (Q(1),Q(1))
    assert wmin>0
    O,N=map(pack,peer['chart']);norm2=dot(N,N);assert norm2>0
    def control(i,j):
        k=(i*nb+j)*dim
        g=grid[k:k+dim]
        return g if win else (*g,Q(1))
    def h_at(i,j,u,v):
        f=basis(A,pa,i,u);g=basis(B,pb,j,v);h=[Q(0)]*4
        for x,s in enumerate(f,i-pa):
            for y,r in enumerate(g,j-pb):
                h=[z+s*r*q for z,q in zip(h,control(x,y))]
        return h
    def domain_choices(hull,axis):
        H,ps,ns,orig,ext=axis;l=min(hull);r=max(hull)
        if not all(x<=l<=r<=y for x,y in (orig,ext)):return []
        return [k for k in range(ps,ns) if H[k]<=l<=r<=H[k+1] and H[k]<H[k+1]]
    def clip(pc,ts,te,uv,depth,addr,pieces,kept):
        ids=[domain_choices(x,y) for x,y in zip(uv,axes)]
        if any(len(c)!=1 for c in ids):
            if depth==12:
                cross=[]
                for q,(ctrl,axis) in enumerate(zip(uv,axes)):
                    T,dp,np,_,_=axis
                    for k in sorted(set(T[dp+1:np])):
                        delta=[x-k for x in ctrl]
                        if delta[0]*delta[-1]<0:
                            cross.append(dict(axis='UV'[q],leftSign=sign(delta[0]),rightSign=sign(delta[-1]),
                                upperInteriorRootCountBernstein=variation(delta),
                                multiplicity=T.count(k),expandedKnotIndex=T.index(k)))
                pieces.append(dict(state='withheld no unique cell covers Bernstein hull',uvSpan=pc,depth=depth,index=addr,
                                   exactKnotCrossingCandidates=cross))
                return
            L,R=zip(*(split(x) for x in uv));mid=(ts+te)/2
            clip(pc,ts,mid,L,depth+1,addr*2,pieces,kept)
            clip(pc,mid,te,R,depth+1,addr*2+1,pieces,kept)
            return
        i,j=(x[0] for x in ids)
        u,v=map(power,uv)
        def side(x,y):
            *G,w=control(x,y)
            return dot([g-w*o for g,o in zip(G,O)],N)
        # Interpolate projected control values by nested polynomial de Boor.
        row=[bore(B,pb,j,v,[[side(x,y)] for y in range(j-pb,j+1)]) for x in range(i-pa,i+1)]
        polynomial=bore(A,pa,i,u,row)
        coeff=bern_from_power(polynomial)
        def independent(t):
            uv0=[cast(x,t) for x in uv]
            raw=basis(K,p,pc,ts+(te-ts)*t)
            assert uv0==[sum(C[l][d]*f for l,f in enumerate(raw,pc-p)) for d in range(2)]
            *G,w=h_at(i,j,*uv0)
            return dot([g-w*o for g,o in zip(G,O)],N),tuple(x/w for x in G)
        for t in (Q(0),Q(1,7),Q(3,11),Q(1)):
            assert cast(coeff,t)==independent(t)[0]
        for t,q in ((0,ts),(1,te)):
            if q in (start,end):
                point=independent(Q(t))[1]
                assert q not in kept or kept[q]==point
                kept[q]=point
        def classes(c,depth=0,index=0):
            ss=sorted(set(map(sign,c)));ends=[sign(c[0]),sign(c[-1])]
            if ss in ([-1],[1]) or ss==[0] or ends[0]*ends[1]<0 or depth==6:
                strict=ss in ([-1],[1])
                v=variation(c);lo=min(map(abs,c)) if strict else Q(0);hi=max(map(abs,c))
                return [dict(depth=depth,index=index,coefficientSigns=ss,endSigns=ends,
                    strictSign=ss[0] if strict else 0,identicallyZero=ss==[0],interiorRootExists=ends[0]*ends[1]<0,
                    upperInteriorRootCountBernstein=v,
                    distanceSquaredMetresBand=[power_floor(lo**2/(norm2*wmax**2)) if lo else None,
                                                power_floor(hi**2/(norm2*wmin**2))+1 if hi else None])]
            L,R=split(c)
            return classes(L,depth+1,index*2)+classes(R,depth+1,index*2+1)
        pieces.append(dict(state='bounded counted cell',uvSpan=pc,depth=depth,index=addr,cell=[i,j],
            residualDegreeBound=len(coeff)-1,residualBernsteinDigest=sha256(repr(coeff).encode()).hexdigest(),
            residual=classes(coeff)))
    pieces=[];kept={}
    for i in range(p,n):
        ts,te=max(start,K[i]),min(end,K[i+1])
        if not ts<te:continue
        def sample(t,j):
            raw=basis(K,p,i,ts+(te-ts)*t)
            return sum(C[l][j]*w for l,w in enumerate(raw,i-p))
        uv=[bern(p,lambda t:sample(t,j)) for j in range(2)]
        clip(i,ts,te,uv,0,0,pieces,kept)
    endpointsConfirmed=set(kept)=={start,end}
    if endpointsConfirmed:assert sha256(repr([kept[t0],kept[t1]]).encode()).hexdigest()==prev['surface']['exactXYZDigest']
    return dict(host=v['host'],peer=peer['host'],peerFin=peer['fin'],pcurveDegree=p,carrierDegrees=[pa,pb],
                positiveHomogeneousWeights=True,rationalCarrier=bool(win),bothEndpointDigestsConfirmed=endpointsConfirmed,pieces=pieces)

out=[]
for r in json.load(sys.stdin):
    for e in r['edges']:
        for v in e['terms']:
            key=r['h'],e['edge'],v['fin']
            if key not in prior:continue
            prev=prior.pop(key)
            assert e['literalPrimary']['value']==0
            out.append(dict(h=r['h'],code=r['code'],edge=e['edge'],fin=v['fin'],**run(v,prev)))
assert not prior
print(json.dumps(sorted(out,key=lambda r:r['edge']),sort_keys=True,separators=(',',':')))
