from fractions import Fraction as F
from pathlib import Path
from collections import Counter
import json,struct,sys
S=Path(sys.argv[1]);p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
prior=json.load(open(sys.argv[2]))
expected={(z['h'],x['edge']):(z,x) for z in prior for x in z['rows']}
def words(s):return [F(x[0]) for x in struct.iter_unpack('>d',bytes.fromhex(s))]
def payload(s):return words(s[2])
def plane(host):return [words(host[k]) for k in ('pvec','normal','x_axis')]
def bin2(q):
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-int(q<F(2)**k)
def span(v,H,J):
    w=v['planar']; deg,dim,n,nk=w['n']
    periodic,rational=w['flags']
    if periodic or deg!=1 or dim!=2+int(rational):return dict(state='not admitted degree-one nonperiodic UV')
    K=payload(w['K']);M=w['M'];C=payload(w['C'])
    assert len(C)==n*dim and len(K)==len(M)
    if len(K)<nk or any(K[nk:]) or any(M[nk:]):return dict(state='knot tail withheld')
    assert all(a<b for a,b in zip(K[:nk],K[1:nk]))
    if any(x not in (1,2) for x in M[:nk]):return dict(state='multiplicity withheld')
    k=[x for x,m in zip(K[:nk],M[:nk]) for _ in range(m)]
    if len(k)!=n+2 or k[0]!=k[1] or k[-2]!=k[-1] or 2 in M[1:nk-1]:return dict(state='nonclamped or discontinuous knot shape')
    lo,hi=sorted(payload(w['p'][i])[0] for i in (0,1))
    if not k[1]<=lo<hi<=k[n]:return dict(state='finite bounds outside canonical interval')
    P=[C[i:i+dim]+([] if rational else [F(1)]) for i in range(0,len(C),dim)]
    if not all(x[-1]>0 for x in P):return dict(state='weight withheld')
    O,N,X=H;Q,D,_=J; Y=cross(N,X)
    if not sq(Y) or not sq(D):return dict(state='degenerate affine chart')
    cuts=sorted({lo,hi,*(x for x in k if lo<x<hi)})
    points=[]
    for t in cuts:
        j=next(j for j in range(1,n) if k[j]<=t<=k[j+1] and k[j]<k[j+1])
        u=(t-k[j])/(k[j+1]-k[j]);V=add(mul(P[j-1],1-u),mul(P[j],u))
        a,b=V[0]/V[2],V[1]/V[2]
        points.append(add(O,add(mul(X,a),mul(Y,b))))
    z=[dot(sub(p,Q),D) for p in points]
    own=[dot(sub(p,O),N) for p in points]
    # Positive weights make each occupied rational degree-one piece traverse its endpoint segment.
    peer='entire trace on peer plane' if not any(z) else 'strictly disjoint from peer plane' if min(z)>0 or max(z)<0 else 'contact without full identity'
    return dict(state='exact finite raw affine trace',pieces=len(cuts)-1,peer=peer,ownPlaneIdentity=not any(own),
                squaredMinimumDistanceToPeerPlaneMetresSquaredBin=bin2(min(abs(x) for x in z)**2/sq(D)) if peer=='strictly disjoint from peer plane' else None,
                unitChart=sq(N)==sq(X)==1 and dot(N,X)==0,peerSigns=[sign(min(z)),sign(max(z))])

out=[];C=Counter()
for z in json.load(sys.stdin):
    for edge,body,off,uses in z['edges']:
        q=expected.pop((z['h'],edge),None)
        if q is None:continue
        src,old=q
        assert src['frame']==z['expandedDigest'] and len(uses)==2
        assert [x[0] for x in uses]==[x['fin'] for x in old['uses']]
        A,B=[plane(u[-1]['host']) for u in uses]
        x,n,_=A;y,m,_=B;assert sq(n) and sq(m)
        d=dot(sub(x,y),m)
        rel='transverse' if sq(cross(n,m)) else 'parallel disjoint' if d else 'coincident'
        C[rel]+=1
        result=[]
        for u,H,J in [(uses[0],A,B),(uses[1],B,A)]:
            a=span(u[-1],H,J);C[a.get('peer',a['state'])]+=1
            result.append(dict(fin=u[0],face=u[4],plane=u[5],**a))
        gap=[r['squaredMinimumDistanceToPeerPlaneMetresSquaredBin'] for i,r in enumerate(result)
             if r.get('peer')=='strictly disjoint from peer plane' and result[1-i].get('ownPlaneIdentity')]
        assert gap
        C['disjoint evaluated finite trims']+=1
        out.append(dict(minimumInterTraceDistanceLowerBoundSquaredMetresBin=max(gap),h=z['h'],frame=z['expandedDigest'],edge=edge,planeRelation=rel,uses=result))
assert not expected
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
