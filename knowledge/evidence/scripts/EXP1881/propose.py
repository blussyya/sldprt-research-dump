from collections import Counter
from hashlib import file_digest
import json,lzma,sys
with open(sys.argv[2],'rb') as f:
    assert file_digest(f,'sha256').hexdigest()==sys.argv[3]
wanted={'GEOMETRIC_OWNER.owner','GEOMETRIC_OWNER.next','GEOMETRIC_OWNER.previous','GEOMETRIC_OWNER.shared_geometry',
        'CONE.geometric_owner','CYLINDER.geometric_owner'}
scope={}
with open(sys.argv[2]) as f:
    for h,i,j,spans in map(json.loads,f):
        frame_key=(h,i,j)
        assert frame_key not in scope
        scope[frame_key]={(a,z,k) for a,z,k,t in spans if k in wanted}
assert len(scope)==289
known=set(scope)
A=Counter(); B=Counter();out=[]
for f in json.load(lzma.open(sys.argv[1])):
    frame_key=(f['h'],f['stream'],f['frame'])
    old=scope.pop(frame_key)
    accepted,withheld=f['accepted'],f['withheld']
    assert {(a,z,k) for a,z,k,*_ in accepted+withheld}==old
    assert len(old)==len(accepted)+len(withheld)
    spans=[]
    for a,z,k,x,n,anchor,checks in accepted:
        assert not any(checks) and z-a in (2,4)
        A[k]+=z-a
        label='local'+k+'.checkedRingLink'
        spans.append([a,z,label,1881,'plain'])
    for a,z,k,v,n,anchor,why in withheld:B[(k,why)]+=z-a
    if spans:
        spans.sort()
        assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
        out.append([*frame_key,spans])
assert not scope and len(out)==len({tuple(q[:3]) for q in out})
assert all(len(q)==4 and tuple(q[:3])in known and len(q[0])==64
           and type(q[1])is int and type(q[2])is int for q in out)
print(json.dumps(out,separators=(',',':')))
print(json.dumps(dict(accepted=A,refused=[[*k,v] for k,v in sorted(B.items())],frames=len(out)),sort_keys=True),file=sys.stderr)
