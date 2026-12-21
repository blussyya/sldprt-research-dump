from collections import Counter
import json,lzma,sys
a=json.load(sys.stdin); rows=[];counts=Counter()
with lzma.open(sys.argv[1]) as f:
    old=json.load(f)
for x,y in zip(a,old,strict=True):
    root=x.pop('rawRoot')
    assert x==y and root[2]==x['list']
    counts[root[1]-root[0]]+=1
    rows.append([x['h'],x['code'],x['config'],x['expandedDigest'],x['owner'],root])
assert len(rows)==978
print(json.dumps(dict(rows=rows,pointerWidths=counts),separators=(',',':')))
