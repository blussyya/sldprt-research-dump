from fractions import Fraction as F
from pathlib import Path
from collections import Counter
import json,struct,sys
S=Path(sys.argv[1]);p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
reference=json.load(open(sys.argv[3]))
keyed={(x['h'],x['edge']):x for x in reference['rows']}
sys.path.insert(0,str(S/'EXP2389'))
from box import cell,plus,minus,times,square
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
    points=[]; uv=[]
    for t in cuts:
        j=next(j for j in range(1,n) if k[j]<=t<=k[j+1] and k[j]<k[j+1])
        u=(t-k[j])/(k[j+1]-k[j]);V=add(mul(P[j-1],1-u),mul(P[j],u))
        a,b=V[0]/V[2],V[1]/V[2]
        uv.append((a,b))
        points.append(add(O,add(mul(X,a),mul(Y,b))))
    z=[dot(sub(p,Q),D) for p in points]
    own=[dot(sub(p,O),N) for p in points]
    # Positive weights make each occupied rational degree-one piece traverse its endpoint segment.
    peer='entire trace on peer plane' if not any(z) else 'strictly disjoint from peer plane' if min(z)>0 or max(z)<0 else 'contact without full identity'
    return dict(state='exact finite raw affine trace',pieces=len(cuts)-1,rawEndpoints=points if payload(w['p'][0])[0]==lo else points[::-1], uv=uv if payload(w['p'][0])[0]==lo else uv[::-1],peer=peer,ownPlaneIdentity=not any(own),
                squaredMinimumDistanceToPeerPlaneMetresSquaredBin=bin2(min(abs(x) for x in z)**2/sq(D)) if peer=='strictly disjoint from peer plane' else None,
                unitChart=sq(N)==sq(X)==1 and dot(N,X)==0,peerSigns=[sign(min(z)),sign(max(z))])

def rounded_bounds(q):
    from math import isqrt
    M=10**18
    a=isqrt(q.numerator*M*M//q.denominator)
    return [a,a if F(a,M)**2==q else a+1]

def compare(q,word):
    assert word['kind']=='positive'
    t,=words(word['bits'])
    return dict(distanceAttometres=rounded_bounds(q),distanceSquaredVsSavedWordSquared=sign(q-t*t),literalExact=q==0)

def dist(P,A,B):
    V=sub(B,A);W=sub(P,A);L=sq(V);assert L>0
    t=min(F(1),max(F(0),dot(W,V)/L))
    return sq(sub(W,mul(V,t)))

def interval_check(H,uv,trim_bits,data):
    O,N,X=H
    tr=data['planar']
    assert len(uv)==2
    def fullcells(raw):
        return [cell(raw[i:i+16]) for i in range(0,len(raw),16)]
    def enc(x):return struct.pack('>d',float(x)).hex()
    tolo=[payload(x)[0] for x in tr['p']]
    K=payload(tr['K']);M=tr['M'];p,d,n,nk=tr['n']
    assert p==1 and n==2 and d==2 and not any(tr['flags']) and M[:nk]==[2,2]
    ctrlbits=tr['C'][2]
    control=[ctrlbits[i:i+32] for i in range(0,len(ctrlbits),32)]
    assert len(control)==2
    def words_equal(pos,U):
        j=0 if pos==K[0] else 1 if pos==K[1] else None
        return j if j is not None and words(control[j])==list(U) else None
    ids=[words_equal(t,U) for t,U in zip(tolo,uv,strict=True)]
    def summ(values):
        p=(F(0),F(0))
        for v in values:p=plus(p,v)
        return p
    def cr(a,b):
        return [minus(times(a[(i+1)%3],b[(i+2)%3]),times(a[(i+2)%3],b[(i+1)%3])) for i in range(3)]
    def da(a,b):return summ(times(c,d) for c,d in zip(a,b,strict=True))
    def gap(U,V):
        q=max(U[0]-V[1],V[0]-U[1],F(0))
        if not q:return None
        k=q.numerator.bit_length()-q.denominator.bit_length()
        return k-int(q<F(2)**k)
    def clip(poly,a,b,c):
        out=[]
        for U,V in zip(poly,poly[1:]+poly[:1],strict=True):
            x=a*U[0]+b*U[1]-c;y=a*V[0]+b*V[1]-c
            if x<=0:out.append(U)
            if x*y<0:
                t=x/(x-y);out.append(tuple(u+t*(v-u) for u,v in zip(U,V,strict=True)))
        return list(dict.fromkeys(out))
    def fixed(AB,xyz,Z,Y):
        (u0,u1),(v0,v1)=AB
        poly=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
        for (l,r),o,z,y in zip(xyz,O,Z,Y,strict=True):
            poly=clip(poly,z,y,r-o)
            poly=clip(poly,-z,-y,o-l)
        return bool(poly)
    vecCells=[fullcells(r[2]) for r in tr['plane']]
    OO,NN,XX=vecCells;YY=cr(NN,XX)
    N2=summ(square(a) for a in NN);assert N2[0]>0
    ratio=times(da(NN,XX),(1/N2[1],1/N2[0]))
    PP=[minus(x,times(n,ratio)) for x,n in zip(XX,NN,strict=True)]
    proj=sub(X,mul(N,dot(X,N)/sq(N)));Y=cross(N,X)
    out=[]
    for j,U,raw in zip(ids,uv,trim_bits,strict=True):
        kind='literal active UV control' if j is not None else 'derived evaluated UV rounded to binary64'
        ab=fullcells(control[j]) if j is not None else [cell(enc(x)) for x in U]
        xyz=fullcells(raw);row={}
        for mode,Z,ZZ in [('raw',X,XX),('projected',proj,PP)]:
            X0=[plus(o,plus(times(ab[0],x),times(ab[1],y))) for o,x,y in zip(OO,ZZ,YY,strict=True)]
            B=[plus((o,o),plus(times(ab[0],(x,x)),times(ab[1],(y,y)))) for o,x,y in zip(O,Z,Y,strict=True)]
            row[mode]=dict(fixedFrameExactCellIntersection=fixed(ab,xyz,Z,Y),
                           fixedFrameAxisGapMetresBins=[gap(a,b) for a,b in zip(B,xyz,strict=True)],
                           freeFrameOuterAxisGapMetresBins=[gap(a,b) for a,b in zip(X0,xyz,strict=True)])
        out.append(dict(activeUVRole=kind,activeControlOrdinal=j,models=row))
    return dict(endpoints=out,jointTwoControlsProved=False)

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
        result=[]; raw=[]
        for u,H,J in [(uses[0],A,B),(uses[1],B,A)]:
            a=span(u[-1],H,J);C[a.get('peer',a['state'])]+=1
            T=a.pop('rawEndpoints'); UV=a.pop('uv')
            assert len(T)==2 and sq(sub(*T))>0
            raw.append(T)
            v=u[-1];P=list(map(words,v['point']));W=list(map(words,v['trim']))
            vertexWords=v['precision'][2:4]
            charts=interval_check(H,UV,v['trim'],v) if u[0] in (604,246) and edge==1269 else None
            result.append(dict(fin=u[0],face=u[4],plane=u[5],**a,pointWordOrder='ownFIN then reciprocal FIN',chartComparison=charts,
                 pairedVertexToTraceBySameOffset=[compare(sq(sub(p,t)),w) for p,t,w in zip(P,T,vertexWords,strict=True)],
                 pairedVertexToTraceByReverseOffset=[compare(sq(sub(p,t)),w) for p,t,w in zip(P,T[::-1],vertexWords,strict=True)],
                 vertexToWholeFiniteTrace=[compare(dist(p,*T),w) for p,w in zip(P,vertexWords,strict=True)],
                 trimXYZToEvaluatedParamEndpointsAttometres=[rounded_bounds(sq(sub(p,t))) for p,t in zip(W,T,strict=True)],
                 originalVertexWords=vertexWords))
        gap=[r['squaredMinimumDistanceToPeerPlaneMetresSquaredBin'] for i,r in enumerate(result)
             if r.get('peer')=='strictly disjoint from peer plane' and result[1-i].get('ownPlaneIdentity')]
        assert gap
        C['disjoint evaluated finite trims']+=1
        base=keyed.pop((z['h'],edge))
        assert base['frame']==z['expandedDigest'] and base['planeRelation']==rel
        assert [(r['fin'],r['plane'],r['peerSigns'],r['ownPlaneIdentity']) for r in result]==[(r['fin'],r['plane'],r['peerSigns'],r['ownPlaneIdentity']) for r in base['uses']]
        T,U=raw
        edgeWord=uses[0][-1]['precision'][0]
        assert edgeWord==uses[1][-1]['precision'][0]
        directed=[max(dist(p,*B) for p in A) for A,B in ((T,U),(U,T))]
        corr=[max(sq(sub(p,q)) for p,q in zip(T,U if j==0 else U[::-1],strict=True)) for j in range(2)]
        # A segment image is unchanged by monotone traversal; parameter pairing here is affine in segment fraction.
        assert all(x>=max(directed) for x in corr)
        out.append(dict(edgeWord=edgeWord, directedInReportFINOrder=[compare(y,edgeWord) for y in directed],hausdorff=compare(max(directed),edgeWord),
                        affineSegmentFractionPairingSameOrReversed=[compare(y,edgeWord) for y in corr],minimumInterTraceDistanceLowerBoundSquaredMetresBin=max(gap),h=z['h'],frame=z['expandedDigest'],edge=edge,planeRelation=rel,uses=result))
assert not expected and not keyed
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
