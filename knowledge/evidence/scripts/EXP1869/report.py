"""Report checked counts and exact archived byte positions for the named fields."""
from collections import Counter
import json,sys
mode=sys.argv[1]
r=json.load(sys.stdin)
frames=r['frames'] if mode=='original' else r
c=Counter();out=[]
for x in frames:
    c.update(x['counts'])
    if not x['associations']:
        continue
    out.append([x['h'],x['stream'],x['frame'],x['streamDigest'],x['expandedDigest'],x['associations']])
assert c['senseWords']==sum(len(f[-1]) for f in out)
assert c['controlTrials']==4*c['senseWords'] and not c['shiftedCompound']
if mode=='original':assert len(frames)==289
print(json.dumps(dict(summary=c,frames=out),sort_keys=True,separators=(',',':')))
