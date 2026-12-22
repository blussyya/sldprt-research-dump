from collections import Counter
from pathlib import Path
import json,sys

S=Path(sys.argv[1])
baseline=json.loads((S/'EXP2255/proof.json').read_bytes())
A=json.load(sys.stdin)
counts=Counter();out=[]
for new,old in zip(A,baseline,strict=True):
    q={k:new[k] for k in ('h','code','group','selection','scope','primary')}
    for f,g in zip(new['frames'],old['frames'],strict=True):
        hits=f['localGeometry'].pop('gapUses')
        for x in hits:
            if x['circular']:
                assert x['carrier']['type']=='LINE' and len(x['incident'])==len(x['route'])==2
                assert all(v['fields']['curve'][1]=='literalNull' for v in x['fins'])
                assert x['geometry'] and x['geometry']['orientation']==1
            else:assert not x['geometry']
        count=Counter((e['carrier']['type'],e['circular'])for e in hits)
        if q['code']==629:
            assert count=={('LINE',True):12} and q['selection']['selected'] is None
            ids={e['edge']['node'] for e in hits}
            assert len(ids)==6
            for node in ids:
                r=[e for e in hits if e['edge']['node']==node]
                assert len(r)==2 and [t['node'] for t in r[0]['fins']]==[t['node'] for t in reversed(r[1]['fins'])]
            counts['ringEdges']+=len(ids)
            counts['ringEndpointUses']+=len(hits)
            counts['ringExactEndpoints']+=sum(x['geometry']['headOn'] for x in hits)
            counts['ringOffEndpoints']+=sum(not x['geometry']['headOn'] for x in hits)
            counts['ringDirectionAgrees']+=sum(x['geometry']['orientation']==1 for x in hits)
        else:
            assert count=={('CIRCLE',False):4}
            assert f['localGeometry']['uses']['lineExact']==24
            counts['positiveControlLineUses']+=24
            counts['controlNotLines']+=len(hits)
        if not hits:continue
        q['frames']=[{k:v for k,v in f.items() if k not in ('localGeometry','finOnly','rootNodes','bodyHeads')}]
        q['withheldUsesExamined']=hits
    assert new==old
    out.append(q)
assert counts['ringEdges']==6 and counts['ringExactEndpoints']==2
print(json.dumps(dict(counts=counts,rows=out),sort_keys=True,separators=(',',':')))
