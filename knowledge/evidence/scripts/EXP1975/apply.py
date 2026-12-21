from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

root=Path(sys.argv[1])
def data(exp,name):
    d=root/f"EXP{exp}"
    m={f:h for h,f in (r.split(maxsplit=1)for r in (d/"SHA256SUMS").read_text().splitlines())}
    b=(d/name).read_bytes()
    assert m[name]==sha256(b).hexdigest()
    return lzma.decompress(b) if name.endswith(".xz") else b

declared={
"localBlend.rollingBallTypeCode":("BLENDED_EDGE.blend_type","c",1),
"localBlend.unitThumbWeightPairBE64":("BLENDED_EDGE.thumb_weight","f",16),
"localBlend.boundaryLiteralNull":("BLENDED_EDGE.boundary","p",4),
"localBlend.startLiteralNull":("BLENDED_EDGE.start","p",2),
"localBlend.endLiteralNull":("BLENDED_EDGE.end","p",2),
"localBlendBound.reversedSupportSelectorBE16":("BLEND_BOUND.boundary","n",2),
"localSPCurve.attributesGroupsLiteralNull":("SP_CURVE.attributes_groups","p",2),
"localIntersection.attributesGroupsLiteralNull":("INTERSECTION.attributes_groups","p",2),
"localIntersection.geometricOwnerLiteralNull":("INTERSECTION.geometric_owner","p",2)
}
raw=data(1969,"residual.ndjson.xz");audit=json.loads(data(1969,"counts.json"))
assert sha256(raw).hexdigest()==audit["residualSHA256"]=="00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c"
delta=data(1974,"delta.json")
wanted={}
for h,i,j,rr in json.loads(delta):
    for a,z,k,exp,state in rr:
        f,t,w=declared[k];key=h,i,j,a,z
        assert exp==1974 and state=="plain" and z-a==w and key not in wanted
        wanted[key]=f,t
assert len(wanted)==44 and sum(z-a for _,_,_,a,z in wanted)==118
out=bytearray();left=Counter();seen=set()
for h,i,j,rr in map(json.loads,raw.splitlines()):
    k=h[:8],i,j
    assert k not in seen;seen.add(k)
    new=[]
    for a,z,f,t in rr:
        hit=wanted.pop((*k,a,z),None)
        if hit is not None:
            assert hit==(f,t)
        else:
            new.append([a,z,f,t]);left[f+"|"+t]+=z-a
    out.extend(json.dumps([h,i,j,new],separators=(",",":")).encode()+b"\n")
assert not wanted and len(seen)==289 and sum(left.values())==78333
assert left["INTERSECTION_DATA.values|f"]==71232 and left["BLENDED_EDGE.range|f"]==32
print(json.dumps(dict(prior=78451,remaining=78333,frames=289,added=118,remainingByDeclaredField=left,
                      priorSHA256=audit["residualSHA256"],residualSHA256=sha256(out).hexdigest(),
                      newDeltaSHA256=sha256(delta).hexdigest()),sort_keys=True,separators=(",",":")))
if len(sys.argv)==3:
    with Path(sys.argv[2]).open("xb") as f:f.write(out)
