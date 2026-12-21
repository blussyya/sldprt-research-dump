from collections import Counter
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
arc=json.load(lzma.open(S/'EXP2166/proof.json.xz'))
z,=json.load(sys.stdin)
assert z['code']==9000 and z['config']==0 and z['previous']==[1,18,48,32] and z['faces']=={'PLANE':14,'CYLINDER':4}
prior,=[q for q in arc['sources'] if q['h']==z['h']]
assert prior['frame']==z['expanded'] and prior['stream']==z['stream'] and prior['body']==z['body']
A={q['edge'] for q in prior['results'] if q['arc'] not in (None,'sameEndpoint')}
assert len(A)==8
C=Counter();result=[]
def sgn(v0):return 1 if v0=='+' else -1
def num(x):return F(struct.unpack('>d',bytes.fromhex(x))[0])
def pow2(q):
    assert q>0
    n=q.numerator.bit_length()-q.denominator.bit_length()
    while F(2)**n>q:n-=1
    while F(2)**(n+1)<=q:n+=1
    return n
for r in z['rims']:
    assert r['status']=='joined'
    if r['carrierType']=='CIRCLE':
        assert r['edge'] in A;A.remove(r['edge']);C['directFiniteArc']+=1
        continue
    assert r['carrierType']=='LINE'
    a=r['source'];O,D=v(a,'pvec'),v(a,'direction')
    assert sq(D)>0
    points=[[num(w)for w in u['point']]for u in r['uses']]
    assert points[0]!=points[1]
    col=[not any(cross(sub(P,O),D))for P in points]
    wants=[sgn(r['curveSense'])*sgn(u['finSense']) for u in r['uses']]
    assert wants[0]==-wants[1]
    observed=sign(dot(sub(points[0],points[1]),D))
    C['pointsOffLine']+=sum(not v0 for v0 in col)
    C['allPointsOnLine']+=all(col)
    C['senseMatchesOnLine']+=all(col) and wants[0]==observed
    C['lineEdges']+=1
    suspects=[]
    for i,q in enumerate(r['uses']):
        S0=q['surface'];role=S0['type'];P=v(S0,'pvec')
        N=v(S0,'normal' if role=='PLANE' else 'axis')
        assert sq(N)>0 and role in ('PLANE','CYLINDER')
        rel=None;measure=None
        if role=='PLANE':
            at0=dot(sub(O,P),N);slope=dot(D,N)
            rel='singlePlaneCrossing' if slope else 'parallelPlaneDisjoint' if at0 else 'lineInPlane'
            hits=[not dot(sub(Q,P),N)for Q in points]
            if rel=='parallelPlaneDisjoint':
                sqd=at0*at0/sq(N);m=pow2(sqd)//2
                assert F(2)**(2*m)<=sqd<F(2)**(2*(m+1))
                measure=m
            assert not (rel=='singlePlaneCrossing' and all(col) and all(hits))
        else:
            R,=v(S0,'radius')
            fn=lambda Q:sq(cross(sub(Q,P),N))-R*R*sq(N)
            rel='lineInCylinder' if not any(cross(D,N)) and fn(O)==0 else 'lineNotContainedByCylinder'
            hits=[not fn(Q)for Q in points]
        C[rel]+=1
        C[role+'_actualEndpointOffSupport']+=sum(not h for h in hits)
        C[role+'_ownFINEndpointOffSupport']+=not hits[i]
        suspects.append(dict(fin=q['fin'],face=q['face'],carrier=S0['id'],family=role,
                             completeLine=rel,endpointOnSupport=hits,uniformDistanceBinMetres=measure))
    result.append(dict(edge=r['edge'],line=a['id'],endpointOnLine=col,orderedSenseMatches=observed==wants[0],
                       uses=suspects))
assert not A and C['lineEdges']==40 and C['directFiniteArc']==8
print(json.dumps(dict(source=z['h'],frame=z['expanded'],stream=z['stream'],body=z['body'],counts=C,results=result),
                 sort_keys=True,separators=(',',':')))
