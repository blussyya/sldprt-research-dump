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
exec(compile((s/'EXP2192/curve_bound.inc').read_text(), 'curve_bound.inc','exec'))
D=diff(*[F(w) for w in h['fin']])
assert inner(D,D)>0
def project0(h):return tuple(v/h[3] for v in h[:3])
def exactHom(t):
    z=uv(t)
    assert z is not None
    return hym(G,*z)
def fit(P,Q0):
    assert P<Q0
    n=2*sum(ax[0] for ax in axes)
    X=[exactHom(P+(Q0-P)*Q(j,n)) for j in range(n+1)]
    B=bezier(X)
    for f in (Q(1,7),Q(2,7),Q(3,11)):
        assert exact_polynomial(B,f)==exactHom(P+(Q0-P)*f)
    return B
def hullExtend(B,f,g):
    assert f<g
    n=len(B)-1
    return bezier([exact_polynomial(B,f+(g-f)*Q(j,n)) for j in range(n+1)])
def product(a,b):
    d,e=len(a)-1,len(b)-1
    return [sum(a[i]*b[k-i]*Q(comb(d,i)*comb(e,k-i),comb(d+e,k)) for i in range(max(0,k-e),min(d,k)+1)) for k in range(d+e+1)]
def derivative_test(C):
    W=[z[3] for z in C]
    F0=[inner(z[:3],D) for z in C]
    d=len(C)-1
    delta=diff(product([d*(b-a) for a,b in zip(F0,F0[1:])],W),
               product(F0,[d*(b-a) for a,b in zip(W,W[1:])]))
    P=all(z>=0 for z in delta) and any(z>0 for z in delta)
    N=all(z<=0 for z in delta) and any(z<0 for z in delta)
    return dict(weightPositive=all(z>0 for z in W),positive=bool(P),negative=bool(N),
                coefficientSigns=sorted({cmp(z) for z in delta}))
lA=a+(b-a)*l;rA=a+(b-a)*r
# The first span has both exact one-cell UV bounds in EXP2197.
assert all(t['exactOneCell'] for t in prior['pieces'][0])
# Recheck the true end-to-end range and root uniqueness of the second span.
for A,B,C,_ in pp:
    a0=-B/(2*A) if A else None
    if A and a0 is not None: assert not 0<a0<1
def slots(t):
    z=uv(t)
    return [max(j for j in range(ax[0],ax[1]) if ax[2][j]<=p)
            for ax,p in zip(axes,z)]
before=[cut[0],cut[1]]; left=[a,lA];right=[rA,b]
P=[fit(*x) for x in (before,left,right)]
assert project0(P[0][-1])==project0(P[1][0])
Ls=slots(sum(left)/2);Rs=slots(sum(right)/2)
assert Ls[0]==Rs[0] and Ls[1]!=Rs[1]
extend=[]
for B,(x,y) in zip(P[1:],(left,right)):
    f,g=(lA-x)/(y-x),(rA-x)/(y-x)
    extend.append(hullExtend(B,f,g))
for B,C,(x,y) in zip(P[1:],extend,(left,right)):
    q=Q(2,7)
    assert exact_polynomial(C,q)==exact_polynomial(B,(lA+q*(rA-lA)-x)/(y-x))
print(json.dumps(dict(edge=row['edge'],frame=row['frame'],fin=peer['fin'],surface=peer['surface'],sourceChord='firstOrderedPointMinusSecond',
                      cells=[Ls,Rs],trueCellIntervals=[derivative_test(x) for x in P],
                      bracketExtension=[derivative_test(x) for x in extend],
                      notEvaluatedAsGeometryOutsideOwnCell=True,bracket=[str(l),str(r)]),sort_keys=True))
