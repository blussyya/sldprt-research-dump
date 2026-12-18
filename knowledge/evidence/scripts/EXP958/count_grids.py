"""EXP-958. Count closed cone grids and check one native diagonal rule."""
from collections import Counter, defaultdict
import json
import lzma
from math import pi
from pathlib import Path
import sys

outputs=[json.loads(lzma.decompress(Path(arg).read_bytes())) for arg in sys.argv[1:]]
assert all(v['counts']==outputs[0]['counts'] for v in outputs)
result=dict(counts=outputs[0]['counts'],cases=[part for v in outputs for part in v['cases']])
pairs=[(part,grid) for part in result['cases'] for grid in part['displayMatches']]
assert len(pairs)==result['counts']['uniqueUniformRing']
by_code=defaultdict(Counter)
counts=Counter()
for part,grid in pairs:
    rings=grid['rings']
    counts['triangles']+=grid['triangles']
    below=rings[0]['sectors']<24
    counts['below24']+=below
    by_code[part['code']]['below24']+=below
    for r in rings:
        e=r['circleBasisPhaseError']
        counts['ringPhasePass']+=e<1e-4
        counts['halfSectorShiftRejected']+=pi/r['sectors']-e>1e-4
    if len(rings)!=2:
        counts['apexFans']+=1
        continue
    counts['twoRingGrids']+=1
    assert not (grid['rising'] and grid['falling'])
    actual=bool(grid['rising'])
    expected=part['feature']['faceSense']==(part['feature']['heightOrder']>0)
    by_code[part['code']]['rising' if actual else 'falling']+=1
    by_code[part['code']]['senseRuleMatch']+=actual==expected
    by_code[part['code']]['senseRuleMismatch']+=actual!=expected
print(json.dumps(dict(corpus=result['counts'],checked=counts,
                      parts=len({q['file'] for q,_ in pairs}),
                      below24Parts=len({q['file'] for q,g in pairs if g['rings'][0]['sectors']<24}),
                      maxSupportError=max(g['maxSupportError'] for _,g in pairs),
                      maxNativePhaseError=max(r['circleBasisPhaseError'] for _,g in pairs for r in g['rings']),
                      byCode=by_code),indent=2,sort_keys=True))
