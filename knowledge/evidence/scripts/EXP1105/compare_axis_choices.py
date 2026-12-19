"""Compare the eight independently checked in-plane axis choices."""
import itertools
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
choices=[(swap,u,v)for swap in (0,1)for u,v in itertools.product((-1,1),repeat=2)]
records={}
counts=[]
for c in choices:
    s='_'.join(map(str,c))
    original=root/f'rf2766-run2-{s}-side-candidates.json'
    repeat=root/f'rf2766-repeat-{s}-side-candidates.json'
    data=original.read_bytes()
    assert data==repeat.read_bytes()
    rows=json.loads(data)
    passed=sum(bool(r['p']['faces'])for r in rows)
    counts.append([*c,len(rows),sum(bool(r['sourceStateCount'])for r in rows),passed])
    for r in rows:
        k=r['file'],r['stream'],r['at']
        base={i:r[i]for i in ('file','stream','at','owner','child','poseAt','primary','secondary','sourceStateCount')}
        if k not in records:
            records[k]={'record':base,'choices':[]}
        else:
            assert base == records[k]['record']
        records[k]['choices'].append([*c,r['p'],r['s']])
print(json.dumps(dict(counts=counts,rows=[r for _,r in sorted(records.items())]),indent=1))
