"""Retain parent pointers only when the five-array source proof replays unchanged."""
from collections import Counter
import json
import lzma
import sys

p=sys.argv[1]
base=list(map(json.loads,lzma.open(p,'rt').read().splitlines()))
observed=list(map(json.loads,sys.stdin))
assert len(base)==len(observed)==2
for x,y in zip(base,observed):
    keep=[]
    assert len(x)==len(y)
    counts=Counter()
    for old,new in zip(x,y):
        rows=new.pop('parents',None)
        if rows is not None:
            assert len(rows)==len(new['associations'])
        assert new==old
        if not rows:
            continue
        for row,e in zip(rows,new['associations']):
            assert (row['surface'],row['face'])==(e['surface'],e['face'])
            assert [x['target'] for x in row['keys']]==[e['nurbs'],e['data']]
            assert not row['controls']['pairMatches']
            counts.update(row['controls'])
        keep.append({**{k:new[k] for k in ('h','config','code','stream','frame','bytes','streamDigest','expandedDigest')},
                     'records':rows})
    print(json.dumps({'frames':keep,'controls':counts},sort_keys=True,separators=(',',':')))
