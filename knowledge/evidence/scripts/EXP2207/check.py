import sys,json,math
from pathlib import Path
s=Path(sys.argv[1]);p=s/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'))
row,=json.load(sys.stdin);assert row['edge']==3295
prior=json.loads(Path(__file__).with_name('e2206-proof.json').read_text())
assert row['frame']==prior['frame'] and row['hash']==prior['source']
peer,=[f for f in row['sides'] if 'peerInput' in f];h=peer['peerInput']
u=h['uv']; assert not u['periodic'] and not u['rational']
ud,uv=curve(u)
raw=h['grid'];assert not any(a['periodic'] for a in raw['axis'])
g,G=shape(raw);assert g is None
axes,controls=G
fr=Q(prior['literalPeerPoint']['parameterFraction'])
lo,hi=[F(q)[0] for q in h['par']]
t=(1-fr)*hi+fr*lo
P=eval_grid(G,*uv(t));assert P==direct(G,*uv(t))==eval_grid(G,*uv(t),alternate=True)
def fixed(v):return (v,v)
def box(v):
    x=float(v);assert math.isfinite(x) and Q(x)==v
    return ((v+Q(math.nextafter(x,-math.inf)))/2,(v+Q(math.nextafter(x,math.inf)))/2)
def plus(a,b):return (a[0]+b[0],a[1]+b[1])
def minus(a,b):return (a[0]-b[1],a[1]-b[0])
def times(a,b):
    z=[x*y for x in a for y in b];return (min(z),max(z))
def div(a,b):
    assert b[0]>0
    return times(a,(1/b[1],1/b[0]))
one=fixed(Q(1))
def de_boor(axis,tab,U,kvar):
    d,n,K,O,E=axis
    B=list(map(box if kvar else fixed,K))
    assert all(B[i][1]<B[i+1][0] for i in range(len(K)-1) if K[i]<K[i+1])
    assert all(U[0]>f[1] and U[1]<e[0] for f,e in [(B[d],B[n])])
    assert all(a<U[0] and U[1]<b for a,b in (O,E))
    inds=[j for j in range(d,n) if B[j][1]<U[0]<=U[1]<B[j+1][0]]
    i,=inds
    V=[list(q) for q in tab[i-d:i+1]]
    for r in range(1,d+1):
        for j in range(d,r-1,-1):
            f=div(minus(U,B[i-d+j]),minus(B[i+1+j-r],B[i-d+j]))
            # Each true blend factor lies in [0,1] by the strict active-span and ordered-knot guards.
            f=(max(Q(0),f[0]),min(Q(1),f[1]));assert f[0]<=f[1]
            V[j]=[plus(times(minus(one,f),a),times(f,b)) for a,b in zip(V[j-1],V[j])]
    return V[-1],i
from math import isqrt
def run(vary):
    movers=set(vary)
    q=[box(x) if 'trim' in movers else fixed(x) for x in [lo,hi]]
    assert q[0][1]<q[1][0]
    T=plus(times(q[1],fixed(1-fr)),times(q[0],fixed(fr)))
    n=ud[1];C=F(u['c']);assert len(C)==2*n
    cb=box if 'uvControls' in movers else fixed
    UV,k=de_boor(ud,[(cb(C[i]),cb(C[i+1])) for i in range(0,len(C),2)],T,'uvKnots' in movers)
    ca=box if 'surfaceControls' in movers else fixed
    grid=[tuple(ca(v) if raw['rational'] or i!=3 else fixed(v) for i,v in enumerate(w)) for w in controls]
    assert all(p[3][0]>0 for p in grid)
    nv=axes[1][1]
    T0=[de_boor(axes[1],grid[i:i+nv],UV[1],'surfaceKnots' in movers) for i in range(0,len(grid),nv)]
    assert len({j for v,j in T0})==1
    H,j=de_boor(axes[0],[v for v,k in T0],UV[0],'surfaceKnots' in movers)
    Q0=[div(x,H[3]) for x in H[:3]]
    assert all(a<=v<=b for v,(a,b) in zip(P,Q0))
    sq=sum(max((v-a)**2,(b-v)**2) for v,(a,b) in zip(P,Q0))
    scale=10**18
    z=isqrt(sq.numerator*scale**2//sq.denominator)+(1 if sq else 0)
    if sq:assert sq<Q(z,scale)**2
    else:assert z==0
    return dict(varied=vary,selectedUvKnot=k,selectedSurfaceKnots=[j,T0[0][1]],
        upperDistanceAttometres=z,positiveIntervalWeight=H[3][0]>0)
m=['uvControls','uvKnots','surfaceControls','surfaceKnots','trim']
result=[run([]),*map(lambda k:run([k]),m),run(m)]
print(json.dumps(dict(edge=row['edge'],frame=row['frame'],parameterFraction=str(fr),source=row['hash'],
 witnessModels=result,binary64CellModel='closed, zero widened, repeated knots move together, declared interval words fixed',
 fixedOriginalReference=True),sort_keys=True))
