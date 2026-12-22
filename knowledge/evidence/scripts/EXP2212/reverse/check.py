import json,sys,math
from pathlib import Path
s=Path(sys.argv[1]);p=s/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'))
exec(compile((s/'EXP2192/curve_bound.inc').read_text(),'curve_bound.inc','exec'))
def prod(a,b):
    d,e=len(a)-1,len(b)-1
    return [sum(a[i]*b[k-i]*Q(comb(d,i)*comb(e,k-i),comb(d+e,k)) for i in range(max(0,k-e),min(d,k)+1)) for k in range(d+e+1)]
prior={q['edge']:q for q in json.loads((Path(__file__).resolve().parent.parent / 'e2197-proof.json').read_text())}
ans=[]
for row in json.load(sys.stdin):
    old=prior[row['edge']];assert row['frame']==old['frame']
    P0,=[f for f in row['sides'] if 'input' in f]
    S0,=[f for f in row['sides'] if 'peerInput' in f]
    h=S0['peerInput']; p0=P0['input'];assert old['peerFin']==S0['fin'] and old['peerSurface']==S0['surface']
    assert not any(p0['flags']) and not h['uv']['periodic'] and not h['uv']['rational']
    ud,uv=curve(h['uv']);assert ud[0]==2
    ax,pv,(O,N,X,Y,J)=plane_inputs(p0)
    if X!=J:
        ans.append(dict(edge=row['edge'],withheld='raw affine chart does not already lie in literal plane'));continue
    shift=Q(0)
    U=F(p0['C'])
    for j,E in enumerate((X,Y)):
        z,w=sqrt_iv(inner(E,E));shift+=max(map(abs,U[j::2]))*max(abs(z-1),abs(w-1))
    lo,hi=[F(q)[0] for q in h['par']]
    lo0,hi0=[F(q)[0] for q in p0['p']]
    g,G=shape(h['grid']);assert g is None and not any(old['periodicSurface'])
    cuts=sorted({lo,hi,*[t for t in ud[2] if lo<t<hi]})
    assert len(cuts)-1==len(old['pieces']) and all(ud[2].count(t)<=2 for t in cuts[1:-1])
    pols=[];checks=[];overlap=0
    def fit(a,b):
        n=2*sum(x[0] for x in G[0])
        B=bezier([hym(G,*uv(a+(b-a)*Q(j,n))) for j in range(n+1)])
        f=Q(1,7);assert exact_polynomial(B,f)==hym(G,*uv(a+(b-a)*f))
        return B
    def extend(B,a,b):
        n=len(B)-1
        return bezier([exact_polynomial(B,a+(b-a)*Q(j,n)) for j in range(n+1)])
    for a,b,rec in zip(cuts,cuts[1:],old['pieces']):
        assert all(z['canonical'] and z['original'] and z['extended'] and not z['criticalOrEndTouches'] and not z['constantInternalKnot'] for z in rec)
        roots=[(j,oid,Q(l),Q(r)) for j,z in enumerate(rec) for oid,n,rat,bracket in z['hits'] for l,r in bracket]
        if not roots:
            assert all(z['exactOneCell'] for z in rec)
            pols.append(fit(a,b));continue
        (j,o,l,r),=roots
        assert 0<l<r<1
        ds,n,K,_,_=G[0][j]; z=sorted(set(K[ds:n+1]))[o]
        c,d=a+(b-a)*l,a+(b-a)*r
        assert (uv(c)[j]-z)*(uv(d)[j]-z)<0 and K.count(z)<=ds
        A,B=fit(a,c),fit(d,b)
        pols.extend([A,B,extend(A,Q(1),(d-a)/(c-a)),extend(B,(c-d)/(b-d),Q(0))])
        overlap+=1
    assert overlap==1 and all(all(x[3]>0 for x in C) for C in pols)
    w=word(row['edgeWord']); thresh=(w+shift)**2
    def point(t):
        u,v=pv(lo0+(hi0-lo0)*t);return tuple(o+u*a+v*b for o,a,b in zip(O,X,Y))
    def check(P):
        valid=[]; near=0;stack=[]
        for C in pols:
            W=[c[3] for c in C]
            X=[prod(D,D) for k in range(3) for D in [[q[k]-P[k]*q[3] for q in C]]]
            D=[(sum(z)-thresh*t,t) for z,t in zip(zip(*X),prod(W,W))]
            stack.append((D,0))
        while stack:
            C,k=stack.pop()
            if all(a>0 for a,b in C):
                valid.append(min(a/b for a,b in C));continue
            x,z=exact_polynomial(C,Q(1,2))
            if x<=0:return None,'enclosureHasNearPoint'
            if k>=15:return None,'unresolved'
            A,B=split(C)
            stack.extend(((B,k+1),(A,k+1)))
        assert valid
        return min(valid)+thresh,None
    totals={}
    out=[]
    for i in range(65):
        if i%4==0:continue
        t=Q(i,64); P=point(t)
        D,why=check(P)
        totals[why or 'strict'] = totals.get(why or 'strict',0)+1
        if D is not None:
            lower=isqrt(D.numerator*10**24//D.denominator)
            delta=Q(lower)-shift*10**12
            v=delta.numerator//delta.denominator
            assert Q(v,10**12)>w
            out.append(dict(fraction=str(t),strictLowerDistancePicometres=v))
            break
    ans.append(dict(edge=row['edge'],frame=row['frame'],piecesIncludingBothBracketCandidates=len(pols),edgeWord=row['edgeWord'][2],witness=out,checks=totals))
assert len(ans)==4
print(json.dumps(ans,sort_keys=True,separators=(',',':')))
