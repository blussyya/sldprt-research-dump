"""Verify exact bounds are scoped to the two FINs and retain EXP1761."""
import json
import lzma
from fractions import Fraction
from pathlib import Path
import sys

new,old=map(Path,sys.argv[1:3])
new=json.loads(new.read_bytes())
old=json.loads(lzma.decompress(old.read_bytes()))
rows=[]
for part in new:
    for r in part['rows']:
        if 'point' not in r:
            continue
        q=r['point']['unroundedSplinePlane']
        d=q.pop('finiteTraceDistance')
        if d is None:
            continue
        assert r['ownership']['edge']==5848 and q['sign']==0
        assert r['point']['peer']['FINSigns']==[0,0]
        assert all(x['exhaustiveConstantV'] for x in q['factorization']['domains'])
        assert [x['FINSign'] for x in d]==['negative','positive']
        assert not rows
        for p in d:
            assert [x['domain'] for x in p['domains']]==['native','commonTyped']
            for x,spans,knots in zip(p['domains'],[[3,6],[6]],[3,2]):
                assert x['sourceSpans']==spans and x['literalBoundaryCount']==knots
                assert x['allHomogeneousCellEndpointsAgree'] and x['leafCount']==len(spans)+x['splits'] and x['allLeavesPositive']
                lo,hi,e=x['minDistanceOutwardDecimalMetres']
                lo,hi=Fraction(int(lo))*Fraction(10)**e,Fraction(int(hi))*Fraction(10)**e
                assert 0<lo<hi and hi/lo<1+Fraction(1,2**19)
        rows=d
assert new==old and len(rows)==2
print(json.dumps(rows,sort_keys=True,separators=(',',':')))
