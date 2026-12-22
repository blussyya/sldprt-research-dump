from collections import defaultdict
import json, sys
rows=json.load(sys.stdin)['rows']
if sys.argv[1]=='net':
    groups=defaultdict(lambda:defaultdict(list))
    for r in rows:groups[r['c']][r['h']].append(r)
    rows=[r for files in groups.values() for h in sorted(files)[:24] for r in files[h][:2]]
    print('net shape hits:',sum(len(v) for f in groups.values() for v in f.values()),file=sys.stderr)
else:
    assert len(rows)==176 and sum(r['guard'] for r in rows)==144
print(json.dumps(dict(rows=rows),separators=(',',':')))
