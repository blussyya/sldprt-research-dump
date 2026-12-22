from collections import defaultdict
from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1])
rows={r['h']:r for r in json.load(sys.stdin)}
prior=json.loads((S/'EXP2172/proof.json').read_bytes())['sources']
K={p['h']:[p['frame'],p['body'],[q['edge'] for q in p['rows'] if q['status']=='noDistinctOwnFinPointsOrSeparateFinCurve']] for p in prior}
K={h:v for h,v in K.items() if v[-1]}
assert sum(len(v[-1]) for v in K.values())==13
rows={h:{**r,'expected':K[h]} for h,r in rows.items() if h in K}
T=defaultdict(list)
for r in json.loads((S/'EXP1650/census.json').read_bytes())['vertexless']:
    T[r['file']].append(r)
assert sum(map(len,T.values()))==20
for p in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows']:
    h=p['h']
    if h not in T:continue
    x=p['explicit']
    assert not x['errors'] and p['sel']['selected']==T[h][0]['config']
    d=rows.setdefault(h,dict(h=h,code=int(p['code']),group=p['group'],sel=p['sel'],
                           counts=[x[k] for k in ('bodies','faces','edges','vertices')],extraOnly=True))
    d['extra']=[[r['edge'],r['carrier'],r['frameExact']] for r in T.pop(h)]
assert not T
print(json.dumps(sorted(rows.values(),key=lambda r:r['h']),separators=(',',':')))
