from collections import defaultdict
import json,sys
rows=json.load(open(sys.argv[2]))['rows']
if sys.argv[1]=='net':
    groups=defaultdict(lambda:defaultdict(list))
    for r in rows:groups[r['c']][r['h']].append(r)
    rows=[r for files in groups.values() for h in sorted(files)[:12] for r in files[h][:2]]
print(json.dumps(dict(rows=rows),separators=(',',':')))
