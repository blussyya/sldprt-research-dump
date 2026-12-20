"""Check exact period seams and incident support identities of vertexless B-curves."""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
# Reuse the pinned exact polynomial interpolation. Its module-level replay is not loaded.
P=S/'EXP1552'/'check.py'
env={}
exec(compile(P.read_text().split('P=json.load(sys.stdin)')[0],str(P),'exec'),env)
bezier,de_boor,dot,cross=map(env.get,('bezier','de_boor','dot','cross'))

def xyz(v):return list(map(F,v))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def norm(a):return dot(a,a)
def mul(a,b):return [x*b for x in a]
def zero(v):return all(x==0 for x in v)
def rat(x):return [x.numerator,x.denominator]
def hash_value(v):return sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()

def bracket(v):
    if not v:return None
    k=(v.numerator.bit_length()-v.denominator.bit_length())//2
    while F(2)**(2*k)>v:k-=1
    while F(2)**(2*k+2)<=v:k+=1
    return [k,k+1]

def restore(p):
    n,d,e=p['count'],p['degree'],p['dim']
    K=[F(k) for k,m in zip(p['knots'],p['mult']) for _ in range(m)]
    if len(K)!=n+d+1 or len(p['controls'])!=n*e or e!=(4 if p['rational'] else 3):
        return None,None
    if not K[d]<K[n] or K!=sorted(K):
        return None,None
    C=[xyz(p['controls'][i:i+e])+([F(1)] if e==3 else []) for i in range(0,n*e,e)]
    return (K,C) if all(x[3]>0 for x in C) else (None,None)

def jet(B,T,order):
    j=len(B)-1
    V=[B[order*j]]
    D=[mul(sub(y,x),F(j)/T) for x,y in zip(B,B[1:])]
    V.append(D[order*(j-1)])
    if j>1:
        dd=[mul(sub(y,x),F(j-1)/T) for x,y in zip(D,D[1:])]
        V.append(dd[order*(j-2)])
    B0,B1,B2=V
    p=[x/B0[3] for x in B0[:3]]
    v=[x/B0[3] for x in sub(B1[:3],mul(p,B1[3]))]
    a=[x/B0[3] for x in sub(sub(B2[:3],mul(p,B2[3])),mul(v,2*B1[3]))]
    return [p,v,a]

def swept(rec,p,K,C):
    geom=rec['geom']
    v=geom['rawSection']
    A=xyz(geom['direction'])
    out={'sectionKind':geom['section'],'sectionId':geom['sectionId']}
    if v is None or zero(A):
        return {**out,'bound':'no literal B_CURVE swept section'}
    K2,C2=restore(v)
    if K2 is None or len(C2)!=len(C) or v['degree']!=p['degree'] or not v['periodic']:
        return {**out,'bound':'different stored basis layout'}
    attempts=[]
    for reverse in (False,True):
        V=C2[::-1]if reverse else C2
        T=[K2[-1]-f for f in K2[::-1]]if reverse else [f-K2[0] for f in K2]
        base=[f-K[0] for f in K]
        matches=[T[j]*base[-1]==base[j]*T[-1] for j in range(len(K))]
        wscale=C[0][3]/V[0][3]
        diff=[sub(mul(x[:3],1/x[3]),mul(y[:3],1/y[3])) for x,y in zip(C,V)]
        exactDelta=all(x==diff[0] for x in diff)
        allParallel=all(zero(cross(A,x)) for x in diff)
        axis=next(i for i,x in enumerate(A) if x)
        lam=[x[axis]/A[axis] for x in diff] if allParallel else None
        attempts.append(dict(reverse=reverse,affineKnots=all(matches),proportionalWeights=all(x[3]==wscale*y[3] for x,y in zip(C,V)),
                             exactDelta=exactDelta,allDeltasAlongSweep=allParallel,
                             firstDeltaAlongSweep=zero(cross(A,diff[0])),
                             axisCoefficientBound=[rat(min(lam)),rat(max(lam))] if lam else None,
                             translationMagnitudeSquared=rat(norm(diff[0])) if exactDelta else None))
    good=[a for a in attempts if a['affineKnots']and a['proportionalWeights']and a['allDeltasAlongSweep']]
    label='no checked period alignment'
    if good:
        label='exact constant translation along swept axis' if any(a['exactDelta']for a in good) else 'exact varying translation along swept axis'
    return {**out,'attempts':attempts,'bound':label}

out=[]
for p in json.load(sys.stdin):
    k={x:p[x] for x in ('h','group','code','config','edge','basis','rawEdge','body','member','primaryDigest','section','degree','rational','basisSense')}
    K,C=restore(p)
    if K is None:
        out.append({**k,'status':'native basis guard refused'})
        continue
    n,d=p['count'],p['degree']
    occupied=[i for i in range(d,n) if K[i]<K[i+1]]
    assert occupied
    first,last=occupied[0],occupied[-1]
    left=bezier(K[first],K[first+1],first,d,K,C)
    right=bezier(K[last],K[last+1],last,d,K,C)
    L=jet(left,K[first+1]-K[first],0)
    R=jet(right,K[last+1]-K[last],1)
    T=K[n]-K[d]
    aliases=[C[i]==C[i+n-d] for i in range(d)]
    translated=[K[i+n-d]-K[i]==T for i in range(2*d+1)]
    fs=[]
    for rec in p['fs']:
        r={x:y for x,y in rec.items() if x!='geom'}
        if rec['kind']=='PLANE':
            O,A=xyz(rec['geom']['p']),xyz(rec['geom']['n'])
            assert not zero(A)
            residual=[dot(A,sub(c[:3],mul(O,c[3])))for c in C]
            witness=None
            if any(residual):
                for i in occupied:
                    T=K[i+1]-K[i]
                    for j in range(1,d+2):
                        t=K[i]+T*F(j,d+2)
                        x=de_boor(t,i,d,K,C)
                        miss=dot(A,sub(x[:3],mul(O,x[3])))
                        if miss:
                            ds=miss*miss/(x[3]*x[3]*norm(A))
                            witness=dict(knotCell=i,interiorParameter=rat(t),signedHomogeneousResidual=rat(miss),
                                         distanceSquared=rat(ds),distancePow2Metres=bracket(ds))
                            break
                    if witness is not None:break
            r.update(bound='whole period in literal plane' if not any(residual) else
                     'exact off-plane interior point' if witness else 'control-plane guard not established',
                     controlsOnPlane=sum(not u for u in residual),controls=len(C),witness=witness)
        else:
            r.update(swept(rec,p,K,C))
        fs.append(r)
    out.append({**k,'status':'basis evaluated','inputDigest':hash_value([p['knots'],p['mult'],p['controls']]),
                'spanCount':len(occupied),'period':rat(T),'aliasExact':aliases,'translatedKnotsExact':translated,
                'jetExact':[u==v for u,v in zip(L,R)],
                'seamTangentParallel':zero(cross(L[1],R[1])),'seamTangentDotSign':(dot(L[1],R[1])>0)-(dot(L[1],R[1])<0),
                'seamFirstDerivativeMissSquared':rat(norm(sub(L[1],R[1]))),'seamPositionMissPow2Metres':bracket(norm(sub(L[0],R[0]))),
                'seamPositionMissSquared':rat(norm(sub(L[0],R[0]))),'supports':fs})
assert len(out)==12
print(json.dumps(out,sort_keys=True,separators=(',',':')))
