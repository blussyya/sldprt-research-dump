from collections import Counter
from hashlib import file_digest
import json,lzma,sys
with open(sys.argv[2],'rb') as f:
    assert file_digest(f,'sha256').hexdigest()==sys.argv[3]
scope={}
with open(sys.argv[2]) as f:
    for h,i,j,spans in map(json.loads,f):
        frame_key=(h,i,j)
        assert frame_key not in scope
        scope[frame_key]={(a,z,k) for a,z,k,t in spans if k in ('REGION.frame','BODY.attribute_chains','BODY.next','BODY.previous')}
assert len(scope)==289
known=set(scope)
A=Counter(); B=Counter(); roles=Counter();out=[]
with lzma.open(sys.argv[1]) as f:
    frames=json.load(f)
for f in frames:
    frame_key=(f['h'],f['stream'],f['frame'])
    old=scope.pop(frame_key)
    accepted=f['accepted'];refused=f['refused']
    assert {(a,z,k) for a,z,k,*_ in accepted+refused}==old
    assert len(old)==len(accepted)+len(refused)
    spans=[]
    for a,z,k,x,role,n,sh in accepted:
        assert not any(sh) and z-a==2
        A[k]+=z-a;roles[role]+=z-a
        spans.append([a,z,role,1871,'plain'])
    for a,z,k,v,why,*_ in refused:B[(k,why,str(v))]+=z-a
    if spans:
        spans.sort()
        assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
        out.append([*frame_key,spans])
assert not scope
assert len(out)==289 and {tuple(r[:3]) for r in out}==known
assert all(len(r)==4 and len(r[0])==64 and all(c in "0123456789abcdef" for c in r[0])
           and type(r[1]) is int and type(r[2]) is int for r in out)
print(json.dumps(out,separators=(',',':')))
print(json.dumps(dict(accepted=A,refused=[[*k,v] for k,v in sorted(B.items())],roles=roles,frames=len(out)),sort_keys=True),file=sys.stderr)
