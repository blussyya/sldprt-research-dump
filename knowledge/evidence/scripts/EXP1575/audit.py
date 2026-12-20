"""Track exact closed-shell certificates separately from census controls."""
from collections import Counter
import json
import lzma
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert len(P)==len({(p['h'],p['config'])for p in P})==41
out={}
for g in ('original','net'):
    r=[p for p in P if p['group']==g]
    a=[p for p in r if p['status'].startswith('exact whole ')]
    out[g]={'candidates':Counter(p['candidate'] for p in r),
            'passes':Counter(p['candidate'] for p in a),
            'distinctDimensionTuples':len({p['dimensionDigest']for p in a}),
            'saveCodes':sorted({p['code']for p in a}),
            'refusals':[{"h":p["h"],"config":p["config"],"status":p["status"],"face":p["face"]}
                        for p in r if p not in a]}
    for p in a:
        n=1 if p['candidate']=='cylinder' else 2
        assert p['vertexCount']==0 and p['edgeCount']==2*n and p['faceCount']==2+n
        assert p['boundaryEuler']==(2 if n==1 else 0)
        assert p['solidRegion']!=p['voidRegion'] and p['solidShell']!=p['voidShell']
        assert set(p['solidFaceChain'])==set(p['voidReversedFaceChain'])
        assert p['controlSingleReversedCapWouldFail'] and p['controlSwappedCapsWouldFail']
        assert p['controlSwappedWallsWouldFail'] if n==2 else p['controlSwappedWallsWouldFail'] is None
        assert p['exactHeightPositive']
        assert [f['axialOutwardSign']for f in p['caps']]==[-1,1]
        assert [f['radialNormalSign']for f in p['walls']]==([1] if n==1 else [-1,1])
        for cap in p['caps']:
            assert {r['wall']for r in cap['rings']}=={w['face']for w in p['walls']}
            assert sorted(r['capWinding']for r in cap['rings'])==([1] if n==1 else [-1,1])
assert out['original']['passes']=={'cylinder':1,'tube':3}
assert out['net']['passes']=={'cylinder':7,'tube':26}
print(json.dumps(out,sort_keys=True,indent=1))
