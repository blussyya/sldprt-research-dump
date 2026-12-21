from collections import Counter
import json
import lzma
import sys
frames=json.load(sys.stdin)
with lzma.open(sys.argv[1]) as f:
    old=json.load(f)
C=Counter();U=Counter()
for a,b in zip(frames,old,strict=True):
    head=a.pop('head'); un=a.pop('unknown')
    assert a==b
    assert len(head)==10
    for n,key,x,z,value,role,shift in head:
        assert not any(a and b for _,a,b in shift)
        C[key,z-x]+=1
    for n,key,x,z,value,_,shift in un:
        U[key,z-x,value]+=1
    a.update(head=head,unknown=un)
print(json.dumps(dict(frames=frames,fields=[[*k,n] for k,n in sorted(C.items())],withheld=[[*k,n] for k,n in sorted(U.items())]),separators=(',',':')))
