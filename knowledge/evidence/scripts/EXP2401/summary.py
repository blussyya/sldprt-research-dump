from collections import Counter
from pathlib import Path
import json
import sys

A,B,C=map(lambda p:json.loads(Path(p).read_bytes()),sys.argv[1:4])
pairs=[q for q in A['rows'] if q['finiteCellArc']['verdict']=='simple arc through one radical join']
assert len(pairs)==14
v={(q['h'],q['vertex']):(q['triple']['status'],q['cellAxialBranchSign']) for q in C['rows']}
assert len(v)==26 and C['counts']['third cylinder verified shared ring']==2
for q in B['rows']:
    for f in q['vertices']:
        if f['triple']:
            k=q['h'],f['id']
            assert k not in v and len(f['triple'])==1
            v[k]=(f['triple'][0]['status'],None)
assert len(v)==28
b=Counter()
j=[]
for q in pairs:
    r=[v.pop((q['h'],f[4])) for f in q['fin']]
    n=sum(t[0]=='strict triple-support witness' for t in r)
    b[n]+=1
    if n==2:
        assert q['finiteCellArc']['endIntervals'][0]==q['finiteCellArc']['endIntervals'][1]
        assert {s for _,s in r}=={-1,1}
        j.append(dict(file=q['h'],code=q['code'],curve=q['curve'],edge=q['edge'],
                      vertices=[f[4] for f in q['fin']],bothThirdSupportsPass=True,samePositiveHalfInterval=True))
assert not v and b=={0:9,1:4,2:1}
assert len(j)==1 and j[0]['file'].startswith('3fdc05bd') and j[0]['edge']==149
print(json.dumps(dict(axes=26,plane=2,strictTripleSupport=6,refusedTripleSupport=22,
                      countsByPassingVertexPerEdge=b,commonArcWithTwoThreeSupportVertexCells=j),
                 sort_keys=True,separators=(',',':')))
