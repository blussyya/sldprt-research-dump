from collections import defaultdict
import json,sys
from pathlib import Path

s,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
rows=[r for r in json.loads(rank.read_bytes())['rows'] if r[-1]=='Config-N-ResolvedFeatures'
      and r[5:7]==['copiedNamingLink.savedSecond','topologyReference.shortTag']]
assert len(rows)==1297 and sum(r[4]-r[3] for r in rows)==34869
assert len({r[0] for r in rows})==58
orig={(h,c,i,a,z,None) for h,i,c,a,z,*_ in rows if z-a in (12,16)}
assert len(orig)==869
known=defaultdict(list)
for h,i,j,rr in json.loads((s/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h,i].extend((a,z) for a,z,*_ in rr)
for exp in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in json.loads((s/f'EXP{exp}'/'proposal.json').read_bytes()):
        known[h,i].append((a,z))
assert all(z<=p or q<=a for h,c,i,a,z,_ in orig for p,q in known[h,i])
if mode=='net':
    orig={tuple(x) for x in json.load(sys.stdin)['rows']}
print(json.dumps(dict(rows=sorted(orig)),separators=(',',':')))
