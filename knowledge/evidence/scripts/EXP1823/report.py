from collections import Counter
import json,sys
counts=Counter()
out=[]
data=json.load(sys.stdin)
if sys.argv[1]=='original':
    assert len(data['frames'])==289
    data=data['frames']
for r in data:
    counts.update(r['counts'])
    if r['counts'].get('allSpun'):
        out.append([r['h'],r['stream'],r['frame'],r['expandedDigest'],r['code'],r['associations']])
assert counts['compoundShiftMatch']==0
if sys.argv[1]=='original':
    assert counts['allSpun']==342
print(json.dumps(dict(counts=counts,frames=out),sort_keys=True,separators=(',',':')))
