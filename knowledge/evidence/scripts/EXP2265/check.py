from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1]);p=json.loads((S/'EXP2233/proof.json').read_bytes())
O={r['h']:r for r in p['rows']}
A,B=[json.loads(Path(x).read_bytes()) for x in sys.argv[2:]]
R=[]; shapes=Counter();pos=Counter()
for a,b in zip(A,B,strict=True):
    old=O[a['h']]
    assert a['h']==b['h'] and a['expandedDigest']==b['expandedDigest']==old['expandedDigest']
    t=Counter(a['trimOwnership'])+Counter(b['trimOwnership'])
    d=a['localPrecision']+b['localPrecision']
    assert sum(t.values())==sum(old['comparisons']['BODY'][0].values())
    assert len({x[1] for x in d})==len(d)
    assert sum(r[9]=='positive' for r in d)==old['comparisons']['EDGE'][0].get('below',0)
    assert sum(r[10]=='positive' for r in d)==old['comparisons']['VERTEX'][0].get('below',0)
    shapes.update(t)
    for z in d:
        pos.update(['/'.join(str(k).lower() if isinstance(k,bool) else k for k in z[4:9])])
        if z[9]=='positive':
            assert z[4:11]==['literalNull','TRIMMED_CURVE','TRIMMED_CURVE',True,True,'positive','positive']
        else:
            assert z[4:11]==['TRIMMED_CURVE','literalNull','literalNull',False,False,'sentinel','positive']
    R.append(dict(h=a['h'],config=a['config'],frame=a['expandedDigest'],trimShapes=t,positiveLocalUses=d))
assert len(R)==16 and sum(shapes.values())==3661
assert pos=={'TRIMMED_CURVE/literalNull/literalNull/false/false':9,
             'literalNull/TRIMMED_CURVE/TRIMMED_CURVE/true/true':19}
assert sum(len({z[0] for z in r['positiveLocalUses'] if z[9]=='positive'}) for r in R)==19
print(json.dumps(dict(sources=R,allTrimShapes=shapes,positiveLocalTrimShapes=pos),sort_keys=True,separators=(',',':')))
