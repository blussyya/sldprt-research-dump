from collections import Counter
from hashlib import file_digest
import json,lzma,sys
with open(sys.argv[2],'rb') as f:
    assert file_digest(f,'sha256').hexdigest()==sys.argv[3]
with open(sys.argv[2]) as f:
    old={(h,i,j):{(a,z,k) for a,z,k,t in v if k.startswith('FIN.')} for h,i,j,v in map(json.loads,f)}
assert len(old)==289
A=Counter(); B=Counter(); roles=Counter();out=[]
for f in json.load(lzma.open(sys.argv[1])):
    frame=(f['h'],f['stream'],f['frame'])
    scope=old.pop(frame)
    accepted=f['accepted'];refused=f['refused']
    assert {(a,z,k) for a,z,k,*_ in accepted+refused}==scope
    assert len(scope)==len(accepted)+len(refused)
    spans=[]
    for a,z,k,x,role,s,sh in accepted:
        assert not any(sh) and z-a==2
        A[k]+=2;roles[role]+=2
        spans.append([a,z,'localFIN.'+role,1862,'plain'])
    for a,z,k,why,*_ in refused:B[k+'|'+why]+=z-a
    if spans:
        spans.sort()
        assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
        out.append([*frame,spans])
assert not old
print(json.dumps(out,separators=(',',':')))
print(json.dumps(dict(accepted=A,refused=B,roles=roles,frames=len(out)),sort_keys=True),file=sys.stderr)
