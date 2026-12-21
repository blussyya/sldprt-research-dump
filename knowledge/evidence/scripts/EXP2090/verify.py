from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
f,=json.load(sys.stdin)
assert (f['config'],f['stream'],f['frame'])==(0,0,0)
parent=S/'EXP2084'
prior={r['curve']:r for r in json.load(open(parent/'proof.json'))['results']}
scope=json.load(open(parent/'controls.json'))
assert len(scope)==len(f['rows'])==7
old=json.load(open(S/'EXP2055/proof.json'))
work={r['curve']:r for r in scope}
assert len(work)==7
counts=Counter()
points=set()
refused=set()
for r in f['rows']:
    i=r['intersection']
    q=work.pop(i)
    a=prior[i]
    assert q['key']==a['key']==[f['h'],0,0] and q['row']==0 and q['nativeFirstLimitEcho']
    assert a['expandedDigest']==f['expandedDigest'] and a['streamDigest']==f['streamDigest']
    assert [r[k] for k in ('chart','data','spline')]==[a['chart'],a['data'],a['support'][1][0]]
    assert r['plane']==5777 and r['ownerType']=='EDGE' and r['edgeBacklinks']==[r['owner']] and r['body']==1
    assert len(r['fin'])==2 and [x['surface']for x in r['fin']]==[r['plane'],r['spline']]
    assert [x['sense']for x in r['fin']]==['+','-'] and len({x['fin'] for x in r['fin']})==2
    assert all(x['isChartSupport'] and x['point'] is not None and x['vertex'] is not None and
               x['pointEqualsLIMIT']==[False,False] and x['auxiliary'] is None and x['uv'] is None for x in r['fin'])
    assert len(r['limits'])==2 and all(x['echoesChart']for x in r['limits'])
    assert [[k,x['id'],[0 if k==0 else prior[i]['typedLimitEchoes'][1][2][0]]]for k,x in enumerate(r['limits'])]==prior[i]['typedLimitEchoes']
    p=[(x,y,z)for x in old if x['surface']==r['spline'] and x['frame']==0 for y in x['rows'] if
       y.get('chart')==r['chart'] and y.get('data')==r['data'] and y['edge']==r['owner'] for z in y.get('tested',[])
       if z['row']==0 and z['roundedBits'] and z['tangentRounded']]
    [(x,y,z)]=p
    assert y['fin']==r['fin'][1]['fin'] and y['peer']==r['fin'][0]['fin'] and z['strictOutsideOriginalU']
    for k in ('sourcePointUses','actualFINAtOrderedPair'):
        assert k in x['counts']
    assert not z['exact'] and z['actual']==[False,False] and not z['tangentEqual']
    r['priorOriginalSideTangentControl']={'sameChartAndNativeFin':True,'roundsToSameXYZ':True,
                                        'explicitVsTangentSquaredBinMetres2':z['explicitTangentSquaredBin']}
    P=[x for x in r['fin'] if not x['pointPlane']['zero']]
    L=[x for x in r['limits'] if not x['plane']['zero']]
    if P or L:refused.add(r['owner'])
    counts['explicitNullAuxiliary']+=2
    counts['actualFINToLIMITComparisons']+=4
    counts['actualFINOnPeerPlane']+=2-len(P)
    counts['offPlaneFINPointUses']+=len(P)
    counts['offPlaneLIMITs']+=len(L)
    counts['chartLimitEchoes']+=2
    points.update(x['point']for x in r['fin'])
assert not work and len(refused)==3 and len(points)==12
print(json.dumps({**f,'counts':counts,'distinctFINPoints':len(points),'offPlaneOwnerEdges':sorted(refused)},sort_keys=True,separators=(',',':')))
