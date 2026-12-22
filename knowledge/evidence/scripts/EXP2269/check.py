from pathlib import Path
import json
import sys
from collections import Counter
S=Path(sys.argv[1])
p=S/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'),globals())
p=S/'EXP2192/curve_bound.inc'
exec(compile(p.read_text().replace('elif k==12:', 'elif k==7:'),str(p),'exec'),globals())
p=S/'EXP2268/check.py'
src=p.read_text()
exec(compile(src[src.index('NULL='):src.index('for e in json.load(sys.stdin):')],str(p),'exec'),globals())
prior={(q['h'],q['edge']):q for q in json.loads((S/'EXP2268/proof.json').read_bytes())['sources'] if q['rawEvaluatorRefusal']}
cohort={r['h']:r for r in json.loads(Path(sys.argv[2]).read_bytes())}

def cubic(s):
    return curve(dict(d=s['n'][0],dim=s['n'][1],n=s['n'][2],mult=s['M'],c=s['C'],knots=s['K'],rational=s['flags'][1]))
def side(f):
    if 'input'in f:
        g=f['input']; L,uv=cubic(g)
        par=[F(k)[0] for k in g['p']]; trim=[F(k) for k in g['xyz']]; vx=[F(k) for k in g['fin']]
        pa,rat=g['flags']
    else:
        g=f['peerInput']; L,uv=curve(g['uv'])
        par=[F(k)[0] for k in g['par']];trim=[F(k) for k in g['trim']];vx=[F(k) for k in g['fin']]
        pa,rat=[g['uv'][k] for k in ('periodic','rational')]
    assert not any(x is None for x in (*par,*trim,*vx))
    d,n,K,D,_=L
    rows=dict(kind=f['kind'],fin=f['fin'],vertices=f['vertices'],face=f['face'],surface=f['surface'],trim=f['trim'],points=f['points'],
        trimPrecision=f['trimPrecision'],spPrecision=f['spPrecision'],vertexWords=f['vertexWords'],
        parameterOrder=cmp(par[1],par[0]),pcurveDegree=d, pcurvePeriodic=pa,pcurveRational=rat,
        finiteNonemptyCanonicalInterval=par[0]!=par[1] and D[0]<=min(par) and max(par)<=D[1],
        literalTrimParameters=[str(k) for k in par],
        occupiedPcurveSpans=sum(min(b,max(par))>max(a,min(par)) for a,b in zip(K[d:n],K[d+1:n+1])))
    return rows,L,uv,par,trim,vx

def ppoint(u,O,X,Y):
    return tuple(o+u[0]*x+u[1]*y for o,x,y in zip(O,X,Y))
def point_segment(p,a,b):
    d=diff(b,a); dd=inner(d,d); assert dd
    t=max(Q(0),min(Q(1),inner(diff(p,a),d)/dd))
    return d2(p,tuple(x+t*y for x,y in zip(a,d)))

out=[]
for e in json.load(sys.stdin):
    src=cohort[e['hash']]
    old,=[r for r in src['targets'] if r[0]==e['edge']]
    assert src['frame']==e['frame'] and e['edgeWord'][0]=='positive'
    p,=[x for x in e['sides'] if x['kind']=='PLANE']
    q,=[x for x in e['sides'] if x['kind']!='PLANE']
    P,a,up,bp,pt,pv=side(p)
    S1,b,us,bs,qt,qv=side(q)
    assert [p['fin'],p['face'],p['vertices'][1]]==old[1:4] and p['vertices']==q['vertices'][::-1] and p['points']==q['points'][::-1] and p['vertexWords']==q['vertexWords'][::-1] and pv==qv[::-1]
    R=dict(h=e['hash'],frame=e['frame'],edge=e['edge'],edgeWord=e['edgeWord'],config=src['config'],sides=[P,S1])
    out.append(R)
    assert q['kind']=='B_SURFACE'
    bound=prior[e['hash'],e['edge']]
    assert [e['frame'],q['fin'],q['surface']]==[bound['frame'],bound['fin'],bound['surface']]
    R['peerPeriodic']=[x['periodic'] for x in q['peerInput']['grid']['axis']]
    if not (P['finiteNonemptyCanonicalInterval'] and S1['finiteNonemptyCanonicalInterval'] and
         not P['pcurvePeriodic'] and not S1['pcurvePeriodic'] and
         not P['pcurveRational'] and not S1['pcurveRational'] and a[0]==b[0]==1):
        R['verdict']='pcurveGuardWithheld';continue
    g=q['peerInput']['grid']
    assert shape(g)==('declaredKnotLayout',None)
    axes=[logical_axis(A) for A in g['axis']]
    assert [a[1] for a in axes]==bound['axes']
    assert all(v is not None for v,_ in axes)
    problem,G=shape(dict(g,axis=[v for v,_ in axes]))
    assert not problem and G is not None
    R['physicalAndLogicalKnotShapes']=bound['axes']
    qknots=sorted({*bs,*[k for k in b[2] if bs[0]<k<bs[1]]})
    assert all(b[2].count(k)<=b[0] for k in qknots[1:-1])
    lohi=[(max(K[d],O[0],E[0]),min(K[n],O[1],E[1])) for d,n,K,O,E in G[0]]
    if not all(l<=w<=r for k in qknots for w,(l,r) in zip(us(k),lohi)):
        R['verdict']='peerUvOutsideDomain';continue
    R['guardedPeerUvWithinDomain']=True
    for A,pp0 in ((a,bp),(b,bs)):
        d,n,K,_,_=A
        assert all(K.count(k)<=d for k in set(K) if K[d]<k<K[n] and min(pp0)<=k<=max(pp0))
    U0=[us(k) for k in qknots]
    for i,(d,n,K,_,_) in enumerate(G[0]):
        l,h=min(u[i] for u in U0),max(u[i] for u in U0)
        if l<h:
            assert all(K.count(k)<=d for k in set(K) if K[d]<k<K[n] and l<=k<=h)
    _,_,(O,N,X,Y,J)=plane_inputs(p['input'])
    if not (inner(N,N) and inner(J,J) and inner(Y,Y)):
        R['verdict']='planeFrameDegenerate';continue
    edge=word(e['edgeWord'])
    pp=[ppoint(up(t),O,X,Y) for t in bp]
    qp=[eval_grid(G,*us(t)) for t in bs]
    assert all(point==eval_grid(G,*us(t),alternate=True)==direct(G,*us(t)) for t,point in zip(bs,qp))
    R['trimOrderEvidence']=[dict(forward=[d2(A,B)<word(v)**2 if v[0]=='positive' else None for A,B,v in zip(x,y,f['vertexWords'])],
        reversed=[d2(A,B)<word(v)**2 if v[0]=='positive' else None for A,B,v in zip(x,y[::-1],f['vertexWords'][::-1])])
        for x,y,f in ((pt,pv,p),(qt,qv,q))]
    R['traceEndsExactlySavedTrim']=[[x==y for x,y in zip(pp,pt)],[x==y for x,y in zip(qp,qt)]]
    assert R['traceEndsExactlySavedTrim'][1]==bound['peerEvaluatedEndsEqualSavedXYZ']
    if P['occupiedPcurveSpans']==1:
        native=[ppoint(up(t),O,X,Y) for t in bp]
        assert up(sum(bp)/2)==tuple((x+y)/2 for x,y in zip(*[up(t) for t in bp]))
        # An actual peer endpoint can exclude every point of the full affine plane trim.
        for j,B in enumerate(qp):
            d=point_segment(B,*native)
            if d>edge**2:
                R['rawAffineWholeOppositePointExclusion']=dict(peerEnd=j,distanceBinMetres=floorbin(d))
                break
    R['verdict']='domainAndEndpointsEvaluated'
    R['rawEvaluatedEndsVsOwnVertexWords']=[
         [cmp(d2(A,B),word(w)**2) for A,B,w in zip(points, vertices,f['vertexWords'])]
         for points,vertices,f in ((pp,pv,p),(qp,qv,q))]
    R['normalizedPlaneEndsVsOwnVertexWords']=[
        cmp(normalized_gap(*up(t),O,J,Y,V)[1],word(w)**2)
        for t,V,w in zip(bp,pv,p['vertexWords'])]
    R['planeExactTransversePerpendicular']=inner(N,X)==0
    R['planeExactOrthonormal']=inner(N,N)==inner(X,X)==1 and inner(N,X)==0
    if (cmp(bp[1],bp[0])==cmp(bs[1],bs[0]) and all(all(x['forward']) and not any(x['reversed']) for x in R['trimOrderEvidence']) ):
        R['wholeAffinePair']=whole_affine_pair(a,b,G,sorted(bp),sorted(bs),up,us,O,N,X,Y,J,edge)
assert all(
    all(r['wholeAffinePair']['modes'][m]['allStrictlyBelowEdgeWord'] for m in
        ('rawAffine','orthogonalAffine','normalizedGeometric'))
    and all(v==-1 for row in r['rawEvaluatedEndsVsOwnVertexWords'] for v in row)
    and r['normalizedPlaneEndsVsOwnVertexWords']==[-1,-1]
    for r in out)
assert len(out)==9 and len({r['edge'] for r in out})==9
print(json.dumps(out,sort_keys=True,separators=(',',':')))
