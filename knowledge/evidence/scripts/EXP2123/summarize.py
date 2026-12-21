from collections import Counter
import json
import sys

source=json.load(sys.stdin)
assert len(source)==14
records=Counter(); bytes0=Counter(); versions=Counter(); R=Counter(); checked=[]
L=Counter(); cones=Counter()
for frame in source:
    for r in frame['rows']:
        versions[frame['code']]+=1
        o=r['routes']['route']
        kind=o['kind'] if o else 'noUniqueRoute'
        status=o['status'] if o else 'unverifiedOwner'
        name=f'{kind}/{status}'
        records[name]+=1; bytes0[name]+=r['coarse']
        for l in r['limits']:
            if l['tag']=='L':L['typedL']+=1;L['exactOwnChartEcho']+=l['ownChartEcho']
        if not o:continue
        for a,b,words in o.get('coneWordComparisons',[]):
            cones['sameTypeDifferentId']+=1
            cones['allWordsEqual']+=all(v for _,v in words)
        if not o.get('pair'):continue
        pair=o['pair']
        assert len(pair)==2
        for a in pair:
            aux=a['auxiliary'][0]
            R['aux_'+aux]+=1
        if status!='boundSameSurfacePair':continue
        P=[a['point'] for a in pair]
        R['vertexlessUses']+=sum(a['vertexless'] for a in pair)
        if not all(P):continue
        R['twoOwnedPOINTs']+=1
        for k in ('literalL','exactRealL','chartEnds','realChartEnds'):
            a,b=[i[k] for i in P]
            R[k+'_forward']+=bool(a[0] and b[1])
            R[k+'_reverse']+=bool(a[1] and b[0])
        a,b=[i['literalL'] for i in P]
        if (a[0] and b[1]) or (a[1] and b[0]):
            checked.append([frame['h'],frame['stream'],frame['frame'],r['curve'],o['edge'],r['order']])
assert sum(records.values())==269
assert sum(bytes0.values())==70784
assert R['aux_encodedNull']==498 and R['twoOwnedPOINTs']==232
assert len(checked)==14 and any(q[0].startswith('d2515121') and q[2]==24 and q[3:5]==[5734,5737] for q in checked)
assert cones=={'sameTypeDifferentId':6,'allWordsEqual':2}
assert records=={'direct/boundSameSurfacePair':160,'wrapped/boundSameSurfacePair':76,
                 'direct/boundDifferentSurfacePair':10,'direct/unboundLoopScope':3,'noUniqueRoute/unverifiedOwner':20}
print(json.dumps(dict(records=records,bytes=bytes0,limitEchoes=L,versions=versions,
                      ownerComparison=R,coneComparisons=cones,exactPairCases=checked),
                 sort_keys=True,separators=(',',':')))
