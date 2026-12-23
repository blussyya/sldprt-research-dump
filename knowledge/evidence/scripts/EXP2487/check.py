from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from math import comb
from pathlib import Path
import json
import struct
import sys

s=Path(sys.argv[1])
prior={(r['h'],r['edge'],r['fin']):r for r in json.load(open(sys.argv[2])) if r['edge'] in (6321,20805)}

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

out=[]
for r in json.load(sys.stdin):
    for e in r['edges']:
        for v in e['terms']:
            key=r['h'],e['edge'],v['fin']
            if key not in prior:continue
            prev=prior.pop(key)
            assert v['actualHostIdentity'] and v['host']==prev['host'] and v['degree']==1 and v['controls']==2 and v['rational']==v['periodic']==0
            inp=v['checkInput']
            P=list(map(word,inp['controls']))
            t0,t1=[word(x['word']) for x in v['parameters']]
            lo,hi=map(word,inp['knots'])
            assert lo<hi and t0!=t1 and lo<=min(t0,t1)<max(t0,t1)<=hi and inp['multiplicity']==[2,2]
            uv0,uv1=[mix(P[:2],P[2:],(t-lo)/(hi-lo)) for t in (t0,t1)]
            a=v['surfaceInput']; peer=a['peer']
            epsilon,=pack(a['edgeWord'])
            assert epsilon>0
            assert not any(a['special'])
            assert prev['surface']['id']==a['id'] and v['other']==peer['fin']
            axes=[]; cuts={Q(0),Q(1)}
            for j,d in enumerate(a['axes']):
                u=pack(d['knots']);m=d['mults'];p=d['degree'];n=d['nVerts']
                assert d['periodic'] in (0,1) and len(u)==d['nKnots']==len(m) and all(x>0 for x in m)
                K=tuple(k for k,w in zip(u,m) for _ in range(w))
                assert len(K)==n+p+1
                with_domain=[(K[p],K[n]),pack(d['original']),pack(d['extended'])]
                assert all(lo<min(uv0[j],uv1[j])<=max(uv0[j],uv1[j])<hi for lo,hi in with_domain)
                axes.append((K,p,n))
                if uv0[j]!=uv1[j]:
                    cuts.update(t for k in u if 0<(t:=(k-uv0[j])/(uv1[j]-uv0[j]))<1)
            A,pa,na=axes[0]; B,pb,nb=axes[1]
            grid=pack(a['grid']); dim=a['dim']; win=a['rational']
            assert dim==(4 if win else 3) and len(grid)==na*nb*dim
            assert not win or min(grid[3::4])>0
            wmin,wmax=(min(grid[3::4]),max(grid[3::4])) if win else (Q(1),Q(1))
            def control(i,j):
                k=(i*nb+j)*dim
                v=grid[k:k+dim]
                return v if win else (*v,Q(1))
            O,N,*rest=map(pack,peer['chart'])
            n2=dot(N,N);assert n2>0
            if peer['type']=='PLANE': radius=None; deg=pa+pb
            else:
                assert peer['type']=='CYLINDER'
                radius,=rest[0]; assert radius>0
                deg=2*(pa+pb)
            pieces=[]; whole=[]
            def bisect(c):
                a=[c[0]];b=[c[-1]]
                while len(c)>1:
                    c=[(x+y)/2 for x,y in zip(c,c[1:])]
                    a.append(c[0]);b.append(c[-1])
                return a,b[::-1]
            def clip(c,depth=0):
                if min(c)>0: return {'within':1,'outside':0,'notResolved':0,'depth':depth}
                if max(c)<0: return {'within':0,'outside':1,'notResolved':0,'depth':depth}
                if depth==14: return {'within':0,'outside':0,'notResolved':1,'depth':depth}
                if not any(c): return {'within':0,'outside':0,'notResolved':1,'depth':depth}
                l,r=[clip(k,depth+1) for k in bisect(c)]
                return {k:(max(l[k],r[k]) if k=='depth' else l[k]+r[k]) for k in l}
            cuts=sorted(cuts)
            for lo,hi in zip(cuts,cuts[1:]):
                # A fixed span controls both inward limits; the peer chart is never evaluated.
                mid=mix(uv0,uv1,(lo+hi)/2)
                choices=[[i for i in range(p,n) if K[i]<K[i+1] and K[i]<=x<=K[i+1]]for (K,p,n),x in zip(axes,mid)]
                if any(len(z)>1 for z in choices):
                    assert all(len(z)==1 or uv0[j]==uv1[j] for j,z in enumerate(choices))
                i,j=[z[-1] for z in choices]
                def h(t):
                    x,y=mix(uv0,uv1,lo+t*(hi-lo))
                    BA,BB=basis(A,pa,i,x),basis(B,pb,j,y)
                    H=[Q(0)]*4
                    for ai,u in enumerate(BA,i-pa):
                        for bi,w in enumerate(BB,j-pb):
                            H=[z+u*w*f for z,f in zip(H,control(ai,bi))]
                    assert H[3]>0
                    return H
                def residual(t):
                    *x,w=h(t);G=tuple(z-w*o for z,o in zip(x,O))
                    q=dot(G,N)
                    return q if radius is None else n2*(dot(G,G)-radius*radius*w*w)-q*q
                c=bern(deg,residual)
                def margins(t):
                    *X,w=h(t)
                    G=tuple(z-w*o for z,o in zip(X,O))
                    d=dot(G,N)
                    if radius is None:
                        return (epsilon**2*n2*w*w-d*d,)
                    assert radius>epsilon
                    R=n2*dot(G,G)-d*d
                    return (R-n2*(radius-epsilon)**2*w*w,n2*(radius+epsilon)**2*w*w-R)
                first=margins(Q(0))
                k=2*(pa+pb)
                proofs=[bern(k,lambda t,j=j:margins(t)[j]) for j in range(len(first))]
                classified=[clip(x) for x in proofs]
                sign=sorted({(z>0)-(z<0) for z in c})
                endpoints=[residual(Q(t)) for t in (0,1)]
                assert endpoints==[c[0],c[-1]]
                strict=sign in ([1],[-1])
                def floor_power(q):
                    t=q.numerator.bit_length()-q.denominator.bit_length()
                    return t-(q<Q(2)**t)
                cl=min(map(abs,c)) if strict else Q(0)
                cu=max(map(abs,c))
                power=2 if radius is None else 1
                lower=cl**power/(n2*wmax*wmax)
                upper=cu**power/(n2*wmin*wmin)
                band=[floor_power(lower) if lower else None, floor_power(upper)+1 if upper else None]
                if radius is not None and upper:
                    # rho+r is at least r and no greater than 2r+upper/r.
                    def sample_radial(t):
                        return abs(residual(t))/(n2*h(t)[3]**2)
                    sample=max(sample_radial(Q(i,8)) for i in range(9))
                    dl=sample/(2*radius+upper/radius)
                    du=upper/radius
                    dist=[floor_power(dl) if dl else None, floor_power(du)+1]
                else:
                    dist=[k//2 if k is not None else None for k in band]
                    if dist[1] is not None and band[1]%2:dist[1]+=1
                pieces.append(dict(degreeBound=deg,coefficientSigns=sign,strictWholePiece=strict,
                                   supremumPeerDistanceBandMetres=dist,
                                   peerResidualMagnitudePowerBand=band,
                                   edgeComparedPolynomial=classified,
                                   thresholdProofDigest=sha256(repr(proofs).encode()).hexdigest(),
                                   endpointSigns=[(z>0)-(z<0) for z in endpoints],digest=sha256(repr((c,lo,hi)).encode()).hexdigest()))
                for t,keep in ((0,lo==0),(1,hi==1)):
                    if keep:
                        *x,w=h(t); whole.append(tuple(q/w for q in x))
            assert sha256(repr(whole).encode()).hexdigest()==prev['surface']['exactXYZDigest']
            out.append(dict(h=r['h'],code=r['code'],edge=e['edge'],fin=v['fin'],host=v['host'],peer=peer['host'],
               peerType=peer['type'],bothEndpointDigestsConfirmed=True,rational=bool(win),
               edgeWordMetres=epsilon.numerator/epsilon.denominator,degrees=[pa,pb],periodicAxes=[q['periodic'] for q in a['axes']],pieces=pieces))
assert not prior
print(json.dumps(sorted(out,key=lambda r:r['edge']),sort_keys=True,separators=(',',':')))
