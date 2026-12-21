from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

def line(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()+b"\n"

root=Path(sys.argv[1])
def data(exp,name):
    d=root/f"EXP{exp}"
    sums={k:h for h,k in (r.split(maxsplit=1) for r in (d/"SHA256SUMS").read_text().splitlines())}
    b=(d/name).read_bytes()
    assert sha256(b).hexdigest()==sums[name]
    return lzma.decompress(b) if name.endswith(".xz") else b

prior=json.loads(data(1963,"counts.json"))
old=data(1963,"residual.ndjson.xz")
assert prior["remaining"]==80863 and sha256(old).hexdigest()==prior["residualSHA256"]
wanted={
  (1966,"localFin.attachedVertexlessLiteralNullSuccessor"):"FIN.next_at_vx",
  (1966,"localFin.unloopedVertexlessLiteralNullSuccessor"):"FIN.next_at_vx",
  (1968,"localRegion.attributesGroupsLiteralNull"):"REGION.attributes_groups",
  (1968,"localRegion.schemaFrameSlotLiteralNull"):"REGION.frame"
}
proposed={}
inputs={}
counts=Counter()
for exp,f in [(1966,"delta.json"),(1968,"delta.json.xz")]:
    raw=data(exp,f);inputs[str(exp)]=sha256(raw).hexdigest()
    for h,i,j,ranges in json.loads(raw):
        for a,z,k,n,state in ranges:
            sig=h,i,j,a,z
            assert sig not in proposed and z-a==2 and state=="plain" and n==exp
            proposed[sig]=wanted[exp,k]
            counts[exp]+=z-a
assert counts=={1966:1124,1968:1288}
out=bytearray();left=Counter();seen=set()
for h,i,j,ranges in map(json.loads,old.splitlines()):
    key=h[:8],i,j
    assert key not in seen
    seen.add(key)
    keep=[]
    for a,z,k,t in ranges:
        sig=(*key,a,z)
        if sig in proposed:
            assert k==proposed.pop(sig) and t=="p"
        else:
            keep.append([a,z,k,t]);left[k+"|"+t]+=z-a
    out.extend(line([h,i,j,keep]))
assert not proposed and len(seen)==289 and sum(left.values())==78451
assert left["INTERSECTION_DATA.values|f"]==71232 and left["ATTRIB_DEF.next|p"]==5936
print(line(dict(prior=80863,remaining=78451,frames=289,removedByExperiment=counts,
                priorSHA256=prior["residualSHA256"],inputDeltas=inputs,
                remainingByDeclaredField=left,residualSHA256=sha256(out).hexdigest())).decode(),end="")
if len(sys.argv)==3:
    with Path(sys.argv[2]).open("xb") as f:f.write(out)
