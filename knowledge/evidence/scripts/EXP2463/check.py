from fractions import Fraction as Q
from hashlib import sha256
from functools import cache
import json
import struct
import sys

def word(s):
    return Q(struct.unpack('>d',bytes.fromhex(s))[0])

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,v): return tuple(a*x for x in v)
def dot(a,b): return sum(x*y for x,y in zip(a,b))

def bore(C,K,p,i,t):
    d=list(C[i-p:i+1])
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            k=i-p+j
            alpha=(t-K[k])/(K[k+p-r+1]-K[k])
            d[j]=add(mul(1-alpha,d[j-1]),mul(alpha,d[j]))
    return d[p]

def at(C,K,p,i,t):
    @cache
    def basis(j,h):
        if h==0:return Q(j==i),Q(0)
        l,d=basis(j,h-1)
        r,e=basis(j+1,h-1)
        a=K[j+h]-K[j];b=K[j+h+1]-K[j+1]
        return ((l*(t-K[j])/a if a else 0)+(r*(K[j+h+1]-t)/b if b else 0),
                ((l+d*(t-K[j]))/a if a else 0)+((-r+e*(K[j+h+1]-t))/b if b else 0))
    b=[basis(j,p) for j in range(i-p,i+1)]
    assert sum(x[0] for x in b)==1 and not sum(x[1] for x in b)
    point,tangent=(tuple(sum(C[i-p+j][k]*v[h] for j,v in enumerate(b)) for k in range(2)) for h in (0,1))
    D=[mul(p/(K[j+p+1]-K[j+1]),sub(C[j+1],C[j])) if K[j+p+1]!=K[j+1] else (Q(0),Q(0)) for j in range(len(C)-1)]
    assert point==bore(C,K,p,i,t)
    assert tangent==bore(D,K[1:-1],p-1,i-1,t)
    return point,tangent

prior=json.load(open(sys.argv[1]))
want={(r['h'],e['edge'],v['fin']):(r,e,v) for r in prior for e in r['edges'] for v in e['terms'] if v['periodic']==1}
assert len(want)==7
out=[]
for f in json.load(sys.stdin):
    for e in f['edges']:
        for v in (a for a in e['terms'] if a['periodic']):
            r,g,h=want.pop((f['h'],e['edge'],v['fin']))
            assert all(f[k]==r[k] for k in ('group','cfg','code','stream','expandedDigest'))
            assert all(e[k]==g[k] for k in ('body','literalPrimary'))
            assert h=={k:x for k,x in v.items() if k!='checkInput'}
            other,=[a for a in g['terms'] if a['fin']==v['other']]
            assert other['other']==v['fin'] and other['periodic']==0
            peer,=[a for a in e['terms'] if a['fin']==v['other']]
            assert other=={k:x for k,x in peer.items() if k!='checkInput'}
            assert peer['actualHostIdentity'] and peer['hostType']=='B_SURFACE'
            z=peer['checkInput']; J=[word(k) for k,m in zip(z['knots'],z['multiplicity']) for _ in range(m)]
            Kp=list(map(word,z['controls']));Cp=list(zip(Kp[::2],Kp[1::2])); np=len(Cp)
            assert peer['degree']==1 and not peer['rational'] and len(J)==np+2
            tp=[word(a['word']) for a in peer['parameters']]
            assert tp==[J[1],J[np]]
            ep=[at(Cp,J,1,next(i for i in range(1,np) if J[i]==tp[0]<J[i+1]),tp[0]), at(Cp,J,1,next(i for i in range(1,np) if J[i]<J[i+1]==tp[1]),tp[1])]
            opposite=dict(host=peer['host'],fin=peer['fin'],UVPositionEquals=ep[0][0]==ep[1][0],UVFirstDerivativeEquals=ep[0][1]==ep[1][1],digest=sha256(repr(ep).encode()).hexdigest())
            q=v['checkInput'];p=v['degree'];n=v['controls']
            K=[word(k) for k,m in zip(q['knots'],q['multiplicity']) for _ in range(m)]
            X=list(map(word,q['controls']));C=list(zip(X[::2],X[1::2]))
            assert p==2 and not v['rational'] and len(K)==n+p+1 and len(C)==n
            t=[word(a['word']) for a in v['parameters']]
            assert t==[Q(0),Q(1)]==[K[p],K[n]]
            ends=[at(C,K,p,next(i for i in range(p,n) if K[i]==0<K[i+1]),t[0]),at(C,K,p,next(i for i in range(p,n) if K[i]<K[i+1]==1),t[1])]
            du=sub(ends[1][0],ends[0][0]);dv=sub(ends[1][1],ends[0][1])
            A,B,*R=[list(map(word,c)) for c in q['chart']]
            perpendicular=dot(A,B)==0
            independent=dot(A,A)*dot(B,B)>dot(A,B)**2
            unit=dot(A,A)==dot(B,B)==1
            if v['hostType']=='PLANE':
                chart='literal affine'
                closed=independent and not any(du) if independent else None
            elif perpendicular and unit and R[0][0]>0:
                chart='unit cylinder, radians and axial metres'
                closed=not any(du)
            else:
                chart='cylinder frame withheld'
                closed=None
            T0,T1=[z[1] for z in ends]
            sameRay=(T0[0]*T1[1]==T0[1]*T1[0] and dot(T0,T1)>0)
            if v['hostType']=='PLANE':
                g0=dot(B,B)
                g1=dot(A,A)*g0-dot(A,B)**2
            else:
                assert chart.startswith('unit cylinder')
                g0,g1=R[0][0]**2,Q(1)
            assert g0>0 and g1>0
            def metric(x,y):return g0*x[0]*y[0]+g1*x[1]*y[1]
            def powerfloor(x):
                assert x>0
                k=x.numerator.bit_length()-x.denominator.bit_length()
                return k-(x<Q(2)**k)
            L0,L1=metric(T0,T0),metric(T1,T1)
            D=metric(T0,T1)
            cross2=g0*g1*(T0[0]*T1[1]-T0[1]*T1[0])**2
            assert L0>0 and L1>0 and D*D+cross2==L0*L1
            sine2=cross2/(L0*L1)
            k=powerfloor(sine2)//2 if sine2 else None
            if k is not None:assert Q(2)**(2*k)<=sine2<Q(2)**(2*k+2)
            angle='acute' if D>0 else 'obtuse' if D<0 else 'right'
            if not cross2:angle='same ray' if D>0 else 'parallel reverse'
            bounds=dict(dotSign=(D>0)-(D<0),crossSquaredSign=int(cross2>0),angle=angle,
                        sinBinPowersOfTwo=[k,k+1] if k is not None else None,
                        derivativeNormSquaredRatioFloorPowerOfTwo=powerfloor(L1/L0),
                        metricDigest=sha256(repr((D,cross2,L0,L1)).encode()).hexdigest())
            out.append(dict(h=f['h'],group=f['group'],edge=e['edge'],fin=v['fin'],other=v['other'],host=v['host'],
                type=v['hostType'],uvEndsEqual=not any(du),uvDerivativeEqual=not any(dv),
                coordinateEquality=[x==0 for x in du],derivativeCoordinateEquality=[x==0 for x in dv],
                sameDirectedTangentRay=sameRay,zeroDerivativeEnds=[not any(z[1]) for z in ends],perpendicular=perpendicular,unit=unit,
                oppositeNonperiodic=opposite,directedWorld=bounds,chart=chart,chartEndpointsEqual=closed,knotMultiplicities=q['multiplicity'],
                exactResultDigest=sha256(repr(ends).encode()).hexdigest()))
assert not want
print(json.dumps(sorted(out,key=lambda a:(a['h'],a['edge'])),indent=2,sort_keys=True))
