"""Count shell incidence and the solid counts seen by the paired STEP reader."""
from pathlib import Path
from collections import Counter
import json,sys

samples,steps=map(Path,sys.argv[1:3])
V={r['id']:r for p in steps.glob('validation-*.jsonl') for r in map(json.loads,p.open())}
fixed=Counter()
failures=[]
kinds=Counter()
for p in sorted(samples.glob('[0-9]*.jsonl')):
    for r in map(json.loads,p.open()):
        old,new,id=r['base'],r['split'],r['id']
        fixed['inputExports']+=1
        fixed['nativeClosedIncidence']+=old['single']==0 and old['more']==0
        fixed['splitClosedIncidence']+=new['single']==0 and new['more']==0
        if new['single'] or new['more']:
            for t in new['paths']:
                kinds['/'.join(t)]+=1
            failures.append([id,r['sha'],old['single'],new['single'],new['more'],new['seamSingle'],V[id]['solids']])
assert fixed['inputExports']==987
print(json.dumps(dict(stats=fixed,edgeKinds=kinds,failures=sorted(failures)),sort_keys=True,indent=2))
