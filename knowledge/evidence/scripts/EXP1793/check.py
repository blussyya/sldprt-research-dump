"""Check exact axis-direction invariants without modifying the saved frames."""
from fractions import Fraction as Q
from pathlib import Path
from collections import Counter
import json,sys
p=Path(sys.argv[1])/'EXP1791/check.py'; s=p.read_text()
ns={};exec(compile(s[:s.index('def test(')],str(p),'exec'),ns)
exact,dot,cross,minus,sgn=[ns[n] for n in ('exact','dot','cross','minus','sgn')]
def sub_sign(L,S,B):
    # Sign of L - S / sqrt(B), through a sign check before squaring.
    a,b=sgn(L),sgn(S)
    if a!=b:return sgn(a-b)
    if a==0:return 0
    return a*sgn(B*L**2-S**2)
def test(raw,p,kind):
    P=exact(raw); o=p['pvec']; A=p['axis'];X=p['x_axis']
    B=dot(A,A); assert B>0
    V=minus(P,o); d=dot(V,A); Z2=d*d/B; R2=dot(V,V)-Z2
    assert R2>=0
    R,=p['radius']
    assert R>=0
    if kind=='CYLINDER':
        a=[sgn(R2-R*R)]
    else:
        s,=p['sin_half_angle'];c,=p['cos_half_angle'];k=s/c
        L=R2-R*R-k*k*Z2
        a=[sub_sign(L,2*R*k*d*q,B) for q in (1,-1)]
        if B==1:assert a==[sgn(R2-(R+q*k*d)**2) for q in (1,-1)]
    return [B==1,dot(X,X)==1,dot(A,X)==0,a]
rows=json.load(sys.stdin); prior=json.load(open(sys.argv[2])); e1792=json.load(open(sys.argv[3]))
lookup={(x['h'],x['trim']):x for x in e1792['rows']}
out=[]; C=Counter()
for r,j in zip(rows,prior,strict=True):
    for f in r['finsWithAlternative']:
        q=f[-1]; src=q.pop('analyticPayload')
        if not src or src['kind']=='TORUS':continue
        K=src['kind']; p={k:exact(v) for k,v in src['words'].items()}
        z={k:lookup[r['h'],f[2]][k] for k in ('h','body','edge','fin','trim','support','kind')}
        b=lookup[r['h'],f[2]]['obs']
        p0={}
        for kind in ('sourceFIN','sourceTrim'):
            x=[test(v,p,K) for v in src[kind]]
            assert len(x)==len(b[kind])==2
            y=[]
            for u,w in zip(x,b[kind]):
                both=u[-1]==w['literalFrameSigns']
                assert not w['exactOrthogonalUnitFrame'] or both
                y.append([*u,both])
                C[K,kind,u[0],u[1],u[2],tuple(u[-1]),both]+=1
            p0[kind]=y
        out.append(z|{'obs':p0})
    assert r==j
assert len(out)==28
print(json.dumps(dict(rows=out,counts=[[*k,v] for k,v in sorted(C.items())]),sort_keys=True,separators=(',',':')))

