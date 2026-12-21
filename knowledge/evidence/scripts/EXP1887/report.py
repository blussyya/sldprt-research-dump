"""Join held-out LIST headers without assigning the three constant fields' purposes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, lzma, sys

raw = sys.stdin.buffer.read()
rows = json.loads(raw)
prior = json.loads(lzma.decompress(Path(sys.argv[1]).read_bytes()))
known = {r['h']:r for r in prior['frames']}
assert len(known)==978 and len(rows)==1000
scope = set()
owners = Counter()
others = Counter()
counts = Counter()
truth = Counter()
for x in rows:
    heads = x['lists']; k = x['h']
    count = len(heads)
    counts[count]+=1
    assert x['totals']==[count,count,count]
    assert len({h['body'] for h in heads})==len({h['list'] for h in heads})==count
    if count:
        scope.add(x['code'])
    if k in known:
        old = known.pop(k)
        [h] = heads
        assert x['streamDigest']==old['streamDigest'] and x['expandedDigest']==old['expandedDigest']
        assert x['config']==old['config'] and h['list']==old['list']
        assert h['chain'][0]['index']==old['block'] and h['body']==old['owner']
    idx = set()
    for h in heads:
        assert not h['why'] and h['exactCount'] and h['directBody']
        [b] = h['chain']
        assert b['index'] not in idx
        idx.add(b['index'])
        ty,n,cap,lb,fb,i,ntr = [r[0] for r in h['shape']]
        [pop,end,offset] = [r[0] if r else None for r in b['roles']]
        assert ty==4 and pop==n and cap==b['allocated']==20 and not end and not b['spare']
        assert lb==fb==b['index'] and i==1 and ntr==1 and h['matchesFirst'] and h['inRange']
        assert offset in (None,0)
        owners['single BODY' if count==1 else 'multibody']+=1
        others['absent' if offset is None else 'literal zero']+=1
        truth['typed occupied head slots']+=b['actualTypedHeads']
        truth['rosters with all occupied heads typed and distinct']+=b['distinctTypedHeads']
        truth['occupied slots']+=pop

assert not known and sum(owners.values())==1061
print(json.dumps(dict(partitions=len(rows),saveCodes=sorted(scope),bodyCountHistogram=counts,ownedRosters=owners,
    indexMapOffset=others,headChecks=truth,rawReportSHA256=sha256(raw).hexdigest()),sort_keys=True,separators=(',',':')))
