"""Verify the signed-plane factor without changing the retained EXP1756 proof."""
import json
import lzma
from pathlib import Path
import sys

new,old=map(Path,sys.argv[1:3])
a=json.loads(new.read_bytes())
b=json.loads(lzma.decompress(old.read_bytes()))
rows={}
for f in a:
    for r in f['rows']:
        if 'point' not in r:
            continue
        q=r['point']['unroundedSplinePlane']
        proof=q.pop('factorization')
        if q['sign']:
            assert proof is None
            continue
        edge=r['ownership']['edge']
        assert edge in (5554,5848,6847) and edge not in rows
        assert proof['VDegree']==1 and proof['VClampedSingleCell'] and proof['VCoefficientCount']==2
        assert proof['positiveWeightControlCount']==2*proof['VBoundaryZeroCoefficientCount']
        assert [x['domain'] for x in proof['domains']]==['native','commonTyped']
        expected={
            5554:[-1,7,'lower',[[3,6],[3]]],
            5848:[-1,7,'lower',[[3,6],[6]]],
            6847:[1,8,'upper',[[3,6,7],[6,7]]],
        }
        sign,count,boundary,spans=expected[edge]
        assert proof['QControlSigns']==[sign]*count and proof['savedVBoundary']==boundary
        for domain,indices in zip(proof['domains'],spans):
            assert domain['exhaustiveConstantV'] and not domain['zeroBoundaryOrdinals']
            assert domain['boundarySigns']==[sign]*(len(indices)+1)
            assert [x['span'] for x in domain['cells']]==indices
            assert all(x['openRoots']==0 and x['bernsteinSigns']==[sign]*4
                       and x['literalBoundarySigns']==x['oneSidedSigns']==[sign]*2
                       for x in domain['cells'])
        rows[edge]=proof
assert a==b and set(rows)=={5554,5848,6847}
print(json.dumps(rows,separators=(',',':'),sort_keys=True))
