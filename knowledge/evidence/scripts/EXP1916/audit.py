"""Distinguish byte equality, different saved geometry words and metadata-only uncertainty."""
import json,sys
from collections import Counter
from itertools import combinations
from pathlib import Path
p=Path(sys.argv[1]); c=json.load((p/'census.json').open()); raw=json.load((p/'native.json').open())
assert len(c['witness'])==21 and len(raw)==4
rows=[]; totals=Counter()
for part in raw:
    assert all(k['rooted'] and k['bodyTypes']==[1] for k in part['configs'])
    for a,b in combinations(part['configs'],2):
        same=a['digest']==b['digest']
        if same:
            assert a['points']==b['points'] and a['radialSHA256']==b['radialSHA256'] and a['topCounts']==b['topCounts']
        pointDiff=a['points']['multisetSHA256']!=b['points']['multisetSHA256']
        radialDiff=a['radialSHA256']!=b['radialSHA256']
        sameTopology=all(a['topCounts'].get(k,0)==b['topCounts'].get(k,0) for k in ('BODY','REGION','SHELL','FACE','LOOP','EDGE','FIN','VERTEX'))
        rawSame=a['streamDigest']==b['streamDigest']
        totals['pairs']+=1; totals['expanded exact repeats']+=same; totals['ordinary exact repeats']+=rawSame
        totals['different stored point/analytic radii']+=pointDiff or radialDiff
        totals['different expanded but same measured geometry fingerprints']+=not same and not (pointDiff or radialDiff)
        rows.append([part['h'],a['id'],b['id'],same,rawSame,sameTopology,pointDiff,radialDiff])
assert totals['pairs']==9 and totals['expanded exact repeats']==2
assert totals['different stored point/analytic radii']==5
assert totals['different expanded but same measured geometry fingerprints']==2
print(json.dumps(dict(counts=totals,pairs=rows),sort_keys=True,separators=(',',':')))
