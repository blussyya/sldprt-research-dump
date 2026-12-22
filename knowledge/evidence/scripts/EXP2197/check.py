import sys,json
from pathlib import Path
s=Path(sys.argv[1])
p=s/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'))
out=[]
for row in json.load(sys.stdin):
    peer,=[f for f in row['sides'] if 'peerInput' in f]
    h=peer['peerInput']
    u=h['uv']; X=dict(edge=row['edge'],peerSurface=peer['surface'],peerFin=peer['fin'],frame=row['frame'],periodicPcurve=u['periodic'],rationalPcurve=u['rational'])
    out.append(X)
    if u['rational'] or u['periodic']:
        X['withheld']='nonpolynomial or periodic pcurve';continue
    d,uv=curve(u);assert d[0]==2
    lo,hi=[F(q)[0] for q in h['par']]
    assert d[2][2]<=lo<hi<=d[2][d[1]]
    cut=sorted({lo,hi,*[t for t in d[2] if lo<t<hi]})
    assert all(d[2].count(t)<=2 for t in cut[1:-1])
    raw=h['grid']
    X['periodicSurface']=[q['periodic'] for q in raw['axis']]
    diagnostic=dict(raw,axis=[dict(q,periodic=False) for q in raw['axis']])
    guard,G=shape(diagnostic)
    if guard:
        X['withheld']=guard;continue
    X['pieces']=[]
    for a,b in zip(cut,cut[1:]):
        L,M,H=map(uv,[a,(a+b)/2,b]); assert L and M and H
        reports=[]
        for i,(deg,n,K,O,E) in enumerate(G[0]):
            C=L[i]; A=2*(H[i]+C-2*M[i]); B=H[i]-C-A
            T=sorted({Q(0),Q(1),*([-B/(2*A)] if A and 0<-B/(2*A)<1 else [])})
            pol=lambda t:A*t*t+B*t+C
            assert pol(Q(1,7))==uv(a+(b-a)/7)[i]
            vals=[pol(t) for t in T]; mn,mx=min(vals),max(vals)
            ctrl=[C,C+B/2,H[i]]
            bins=sorted(set(K[deg:n+1]))
            hits=[]; touch=[]; rational=irrational=constant=0
            for k in bins[1:-1]:
                if mn==mx==k:constant+=1;continue
                if not mn<=k<=mx:continue
                segments=[(l,r) for l,r in zip(T,T[1:]) if (pol(l)-k)*(pol(r)-k)<0]
                count=len(segments)
                if count:
                    disc=B*B-4*A*(C-k) if A else 0
                    exact=not A or (isqrt(disc.numerator)**2==disc.numerator and isqrt(disc.denominator)**2==disc.denominator)
                    if exact:rational+=count
                    else:irrational+=count
                    brackets=[]
                    for l,r in segments:
                        neg=pol(l)<k
                        for _ in range(32):
                            t=(l+r)/2
                            if pol(t)==k:
                                assert exact;l=r=t;break
                            if (pol(t)<k)==neg:l=t
                            else:r=t
                        assert l==r or (pol(l)-k)*(pol(r)-k)<0
                        brackets.append([str(l),str(r)])
                    hits.append([bins.index(k),count,exact,brackets])
                touch.extend([bins.index(k)]*sum(z==k for z in vals))
            reports.append(dict(canonical=K[deg]<=mn<=mx<=K[n],original=O[0]<=mn<=mx<=O[1],extended=E[0]<=mn<=mx<=E[1],
               controlHullCanonical=K[deg]<=min(ctrl)<=max(ctrl)<=K[n],
               exactOneCell=any(l<=mn<=mx<=r for l,r in zip(bins,bins[1:])),
               controlHullOneCell=any(l<=min(ctrl)<=max(ctrl)<=r for l,r in zip(bins,bins[1:])),
               hits=hits,criticalOrEndTouches=touch,constantInternalKnot=constant,rationalCrosses=rational,irrationalCrosses=irrational))
        X['pieces'].append(reports)
assert len(out)==10
print(json.dumps(out,sort_keys=True,separators=(',',':')))
