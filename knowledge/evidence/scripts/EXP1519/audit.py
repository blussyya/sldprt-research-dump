"""Check the matched names, exact plane predicates and negative controls."""
from collections import Counter
import json,lzma
from pathlib import Path
import sys

def read(p):
    p=Path(p)
    return json.loads(lzma.open(p,'rt').read()if p.suffix=='.xz' else p.read_text())

def key(r):
    return (r['h'],r['i'],r['a'])

p,q=map(read,sys.argv[1:3])
assert len(p)==2 and len(q)==62 and len({x['h'] for x in q})==12
bounds={}
for kind,rs in (('original',p),('net',q)):
    counts=Counter()
    hits={}
    for a in rs:
        for r in a['observations']:
            counts['candidateNativeHistoryRows']+=1
            k=r['name']
            if not (k[0]==74 and k[3]==0 and k[4:]==a['words']):continue
            counts['shiftedGeometry']+=sum(all(v is not None for v in x)
                 and x[0]<=1e-9 and x[1]<=1e-12 and x[2]<=1e-12 for x in r['shiftedPlane'])
            u=r['plane']
            if u is None or u[0]>1e-9 or u[1]>1e-12:continue
            lit=r['literalPlane']
            assert lit is not None and lit['directionUnit']
            hits.setdefault(key(a),Counter())[r['id']]+=1
            counts['embeddedPlaneWitnesses']+=1
            counts['exactPlaneAndParallel']+=bool(lit['pointOnPlane'] and lit['directionParallel'])
            if kind=='net':
                assert not lit['pointOnPlane'] and not lit['directionParallel']
                assert 0<u[0]<4.64e-33 and 0<u[1]<1.75e-16
    assert counts['shiftedGeometry']==0
    bounds[kind]=dict(counts=counts, hits=[[list(k), sorted(v.items())]for k,v in sorted(hits.items())])
p0=next(iter(sorted(p,key=key)))
assert p0['h'].startswith('a0ab30c8')
assert bounds['original']['counts']['candidateNativeHistoryRows']==124
assert bounds['original']['counts']['exactPlaneAndParallel']==30
assert [x[1]for x in bounds['original']['hits']]==[[(84,8),(229,7),(245,7)],[(88,8)]]
assert len(bounds['net']['hits'])==1 and bounds['net']['hits'][0][0][0].startswith('0e58185e')
assert bounds['net']['counts']['exactPlaneAndParallel']==0
print(json.dumps(bounds,sort_keys=True,separators=(',',':')))
