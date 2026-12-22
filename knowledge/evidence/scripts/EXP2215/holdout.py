from collections import defaultdict
import json,sys
codes={r['c']for r in json.load(open(sys.argv[1]))}
R=defaultdict(dict)
for r in json.load(sys.stdin)['rows']:
    if r['c'] not in codes:continue
    R[r['c']].setdefault(r['h'],[]).append(r)
rows=[]
for c,files in sorted(R.items()):
    for h,rr in sorted(files.items())[:24]:
        rows.extend(rr[:2])
print(json.dumps(dict(rows=rows),sort_keys=True,separators=(',',':')))
