import sys,json
from pathlib import Path
s=Path(sys.argv[1]); p=s/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'))
row,=json.load(sys.stdin)
assert row['edge']==3295
prior,=[q for q in json.loads(Path(__file__).with_name('e2197-proof.json').read_text()) if q['edge']==row['edge']]
assert prior['frame']==row['frame']
peer,=[f for f in row['sides'] if 'peerInput' in f]
assert peer['surface']==prior['peerSurface'] and peer['fin']==prior['peerFin']
h=peer['peerInput'];u=h['uv']
assert not u['rational'] and not u['periodic']
ud,uv=curve(u);assert ud[0]==2
lo,hi=[F(q)[0] for q in h['par']]
cut=sorted({lo,hi,*[t for t in ud[2] if lo<t<hi]})
assert len(cut)==3 and ud[2].count(cut[1])<=2
raw=h['grid'];assert not any(a['periodic'] for a in raw['axis'])
g,G=shape(raw);assert g is None
axes,controls=G
k=1; ai=1; a,b=cut[k:k+2]
hit,=prior['pieces'][k][ai]['hits']
ordinal,count,rational,brackets=hit;assert count==1 and not rational
l,r=map(Q,brackets[0]);assert 0<l<r<1 and r-l<=Q(1,2**32)
uv0,uv1,uv2=map(uv,(a,(a+b)/2,b))
pp=[]
for i in range(2):
    C=uv0[i]; A=2*(uv2[i]+C-2*uv1[i]); B=uv2[i]-C-A
    form=lambda t:A*t*t+B*t+C
    assert form(Q(1,7))==uv(a+(b-a)/7)[i]
    critical=-B/(2*A) if A else None
    points=[l,r]+([critical] if critical is not None and l<critical<r else [])
    low,high=min(map(form,points)),max(map(form,points))
    d,n,K,O,E=axes[i];z=sorted(set(K[d:n+1]))
    assert max(K[d],O[0],E[0])<=low<=high<=min(K[n],O[1],E[1])
    inside=[t for t in z[1:-1] if low<=t<=high]
    if i==ai:
        assert inside==[z[ordinal]] and (form(l)-inside[0])*(form(r)-inside[0])<0
        assert K.count(inside[0])<=d and (2*A*l+B)*(2*A*r+B)>0
    else:assert not inside
    pp.append((A,B,C,max(abs(2*A*l+B),abs(2*A*r+B))))
d0,n0,K0,_,_=axes[0];d1,n1,K1,_,_=axes[1]
assert len(controls)==n0*n1
grid=[controls[j:j+n1] for j in range(0,len(controls),n1)]
w=min(c[3] for c in controls);assert w>0
M=[max(abs(c[i]) for c in controls) for i in range(3)]
limits=[]
for j,(d,n,K,_,_) in enumerate(axes):
    lines=tuple(zip(*grid)) if j==0 else grid
    H=[]
    for line in lines:
        for i,(A,B) in enumerate(zip(line,line[1:])):
            scale=K[i+d+1]-K[i+1]
            if scale==0:
                # A derivative coefficient on a collapsed basis has no support.
                continue
            assert scale>0
            H.append(tuple(d*(v-u)/scale for u,v in zip(A,B)))
    L=[max(abs(q[i]) for q in H) for i in range(4)]
    limits.append([L[i]/w+M[i]*L[3]/w**2 for i in range(3)])
component=[sum(L[i]*p[3] for L,p in zip(limits,pp))*(r-l) for i in range(3)]
sq=sum(t*t for t in component)
assert sq>0
top=isqrt(sq.numerator*10**24//sq.denominator)+1
assert sq<Q(top,10**12)**2
def x(t):
    u,v=uv(a+(b-a)*t)
    P=eval_grid(G,u,v);assert P==eval_grid(G,u,v,alternate=True)==direct(G,u,v)
    return P
Y=[x(t) for t in (l,(l+r)/2,r)]
assert all(d2(B,A)<=sq for A in Y for B in Y)
print(json.dumps(dict(edge=row['edge'],frame=row['frame'],peer=peer['surface'],fin=peer['fin'],
  bracket=[str(l),str(r)],cutAxis=ai,hasExactlyOneCrossedKnot=True,strictUVDerivativeOnCrossingAxis=True,
  nonperiodic=True,positiveWeights=True,sourceGridDegrees=[d0,d1],proofIsLocal=True,
  maxPairDistanceUpperPicometres=top,exactWitnessPairs=3),sort_keys=True))
