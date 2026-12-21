"""Summarize typed comparator coverage without retaining every native match."""
import collections
import json
import sys

rows=json.load(sys.stdin)
assert len(rows)==20 and len({r['cfg'] for r in rows})==4
output=[]
for r in rows:
    count=collections.Counter()
    for n in r.pop('names'):
        prefix='own' if n[0]==r['cfg'] else 'sibling'
        count[f'{prefix}:{n[5]}:{n[8]}:{n[9]}']+=1
        for d,match in zip((-4,-2,0,2,4),n[-1]):
            if match[0]:count[f'{prefix}:first:{d}']+=1
            if match[1]:count[f'{prefix}:pair:{d}']+=1
    assert all(':first:' not in k and ':pair:' not in k for k in count)
    assert not r['checks']
    assert sum(w[1] for k,w in r['cohorts'] if k.startswith('same:'))>0
    r['namedComparators']=sorted(count.items())
    r.pop('stamp')
    output.append(r)
print(json.dumps(output,separators=(',',':')))
