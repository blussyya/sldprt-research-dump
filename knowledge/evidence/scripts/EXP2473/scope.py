from pathlib import Path
from collections import defaultdict
import json,lzma,sys
S=Path(sys.argv[1])
R=json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows']
orig=[r for r in R if r['group']=='original']
assert len(orig)==217 and sum(x['sel']['selected'] is not None for x in orig)==214
A=defaultdict(list)
N={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(S/'EXP1670/scope.json.xz'))}
for r in json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']:
    v=N[r['h'],r['stream'],r['frame']]
    assert [v['start'],v['end']]==r['offsets']
    A[r['h']].append([r,v])
P={r['h']:[r['cfg'],r['stream'],r['expandedDigest']] for r in json.load(lzma.open(S/'EXP2412/proof.json.xz')) if r['group']=='original'}
print(json.dumps(dict(rows=[[r['h'],r['code'],r['sel']['selected'],r.get('primaryFaces'),r.get('primaryUnreadable')]for r in orig],
                      frames=A,primary=P),sort_keys=True,separators=(',',':')))
