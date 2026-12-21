from collections import Counter
from hashlib import sha256
import json
import sys

rows=json.load(sys.stdin)
counts=Counter();by=Counter();examples={}; normal=[]
for f in rows:
    for a,z,k,target,role,scope,controls in f['accepted']:
        assert k=='FIN.next_at_vx' and z-a in (2,4) and not any(controls)
        counts[role]+=1; by[role+':'+str(z-a)]+=1
        if role not in examples:examples[role]=[f['h'],f['code'],f['config'],f['expandedDigest'],a,z,target,scope]
    for a,z,k,reason,*q in f['refused']:
        counts['refused:'+reason]+=1
        if 'refused:'+reason not in examples:examples['refused:'+reason]=[f['h'],f['code'],f['config'],a,z,*q]
    normal.append([f['h'],f['code'],f['config'],len(f['accepted']),len(f['refused'])])
print(json.dumps({'counts':counts,'widths':by,'examples':examples,'nativeFilesWithFIN':len(rows),
 'scopeDigest':sha256(json.dumps(rows,separators=(',',':'),sort_keys=True).encode()).hexdigest(),'files':normal},separators=(',',':'),sort_keys=True))
