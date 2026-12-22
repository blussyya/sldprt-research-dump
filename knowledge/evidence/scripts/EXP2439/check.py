from fractions import Fraction as F
from pathlib import Path
from collections import Counter
import json,struct,sys
S=Path(sys.argv[1]);p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
reference=json.load(open(sys.argv[3]))
keyed={(x['h'],x['edge']):x for x in reference['rows']}
sys.path.insert(0,str(S/'EXP2389'))
from box import cell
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

def interpolation_models(H, uv, trim, trim_bits, fin, words0):
    from math import isqrt
    O,N,X=H
    nn=sq(N)
    x=dot(X,N)
    proj=sub(X,mul(N,x/nn))
    assert sq(proj)>0
    Y=cross(N,X)
    assert Y==cross(N,proj) and dot(N,proj)==dot(N,Y)==0
    # Keep the literal normal; only the projected reference is scaled in the third model.
    G=1/sq(proj);M=1<<180
    k=isqrt(G.numerator*M*M//G.denominator)
    g0=F(k,M);g1=g0 if g0*g0==G else F(k+1,M)
    assert 0<g0 and g0*g0<=G<=g1*g1
    def box(o,d,lo,hi):
        return [(min(x+y*lo,x+y*hi),max(x+y*lo,x+y*hi)) for x,y in zip(o,d,strict=True)]
    def sq_box(P,T):
        lo=hi=F(0)
        for (l,h),t in zip(P,T,strict=True):
            a,b=l-t,h-t;lo+=0 if a<=0<=b else min(a*a,b*b);hi+=max(a*a,b*b)
        return lo,hi
    def test(P,T,word=None):
        l,h=sq_box(P,T)
        a,b=rounded_bounds(l)[0],rounded_bounds(h)[1]
        d=dict(attometres=[a,b],exactEqual=h==0,strictlyDifferent=l>0)
        if word:
            assert word['kind']=='positive'
            t,=words(word['bits'])
            d['vsVertexWord']=-1 if h<t*t else 1 if l>t*t else 0
        return d
    def compare_cells(P,b):
        ranges=[cell(b[i:i+16]) for i in range(0,len(b),16)]
        if any(d<a or b<c for (a,b),(c,d) in zip(ranges,P,strict=True)):return 'excluded'
        if all(a<=c<=d<=b for (a,b),(c,d) in zip(ranges,P,strict=True)):return 'entire enclosure inside closed cells'
        return 'inconclusive'
    result={}
    for mode,Z,L,H in [('raw',X,F(1),F(1)),('projected',proj,F(1),F(1)),('scaledProjection',proj,g0,g1)]:
        Q=[box(O,add(mul(Z,a),mul(Y,b)),L,H) for a,b in uv]
        normalDots=[a*dot(Z,N)+b*dot(Y,N) for a,b in uv]
        if mode=='scaledProjection':
            assert not any(normalDots)
        v0,v1=min(normalDots),max(normalDots)
        # The degree-one positive-weight span takes the full interval between its endpoint values.
        lo=0 if v0<=0<=v1 else min(v0*v0,v1*v1)/nn
        hi=max(v0*v0,v1*v1)/nn
        result[mode]=dict(ownPlaneDistanceOverWholeSpanAttometres=[rounded_bounds(lo)[0],rounded_bounds(hi)[1]],
                          signedOwnPlaneRangeSigns=[sign(v0),sign(v1)],
                          trimXYZClosedCells=[compare_cells(p,t) for p,t in zip(Q,trim_bits,strict=True)],
                          trimXYZ=[test(p,t) for p,t in zip(Q,trim,strict=True)],
                          ownThenReciprocalFIN=[test(p,t,w) for p,t,w in zip(Q,fin,words0,strict=True)],
                          reciprocalThenOwnFIN=[test(p,t,w) for p,t,w in zip(Q,fin[::-1],words0[::-1],strict=True)])
    return dict(rawReferenceDotNormalSign=sign(x),identicalRawAndProjected=(x==0),
                identicalProjectedAndScaled=(G==1),models=result)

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
            charts=interpolation_models(H,UV,W,v['trim'],P,vertexWords)
            assert charts['identicalRawAndProjected']==a['ownPlaneIdentity']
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
