from collections import defaultdict
import json
import sys

C=defaultdict(list)
for r in json.load(open(sys.argv[1]))['rows']:
    if r[-1]:
        C[r[2]].append(r)
out=[]
for code,rows in sorted(C.items()):
    seen=set()
    for r in sorted(rows,key=lambda v:(v[0],v[1])):
        if r[0] in seen:
            continue
        if len(seen)==3:
            break
        out.append(r)
        seen.add(r[0])
print(json.dumps(dict(rows=out),sort_keys=True,separators=(',',':')))
