from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

root=Path(sys.argv[1])
def data(exp,name):
    d=root/f"EXP{exp}"
    sums={f:h for h,f in (l.split(maxsplit=1)for l in (d/"SHA256SUMS").read_text().splitlines())}
    b=(d/name).read_bytes()
    assert sha256(b).hexdigest()==sums[name]
    return lzma.decompress(b) if name.endswith(".xz") else b

old=json.loads(data(1959,"counts.json"))
raw=data(1959,"residual.ndjson.xz")
assert old["remaining"]==84247 and old["residualSHA256"]==sha256(raw).hexdigest()
expected={
 (1956,"intersectionData.sampledSweptTravelVBE64"):("INTERSECTION_DATA.values","f",8),
 (1961,"localTrimmedCurve.attributesGroupsLiteralNull"):("TRIMMED_CURVE.attributes_groups","p",2),
 (1961,"localTrimmedCurve.geometricOwnerLiteralNull"):("TRIMMED_CURVE.geometric_owner","p",2)
}
ledger=[]; scopes={}
for h,i,j,rr in map(json.loads,raw.splitlines()):
    k=h[:8],i,j
    assert k not in scopes and all(a[1]<=z[0] for a,z in zip(rr,rr[1:]))
    scopes[k]=rr,[r[0] for r in rr]
    ledger.append((h,i,j,k,rr))
assert len(ledger)==289 and sum(z-a for h,i,j,k,rs in ledger for a,z,*_ in rs)==84247
hits=defaultdict(list)
counts=Counter()
deltas={}
for exp in (1956,1961):
    b=data(exp,"delta.json")
    deltas[str(exp)]=sha256(b).hexdigest()
    for h,i,j,rr in json.loads(b):
        k=h,i,j
        ranges,starts=scopes[k]
        for a,z,label,edition,prior in rr:
            want,kind,width=expected[exp,label]
            ri=bisect_right(starts,a)-1
            assert edition==exp and prior=="plain" and z-a==width and ri>=0
            start,end,declared,t=ranges[ri]
            assert start<=a<z<=end and (declared,t)==(want,kind)
            if exp==1961:assert (a,z)==(start,end)
            hits[k,ri].append((a,z,exp))
            counts[exp]+=width
assert counts=={1956:48,1961:3336}
new=bytearray()
left=Counter()
for h,i,j,k,rr in ledger:
    after=[]
    for ri,(a,z,l,t)in enumerate(rr):
        at=a
        for x,y,_exp in sorted(hits.pop((k,ri),[])):
            assert at<=x<y<=z
            if at<x:after.append([at,x,l,t])
            at=y
        if at<z:after.append([at,z,l,t])
    for a,z,l,t in after:left[l+"|"+t]+=z-a
    new.extend(json.dumps([h,i,j,after],separators=(",",":")).encode()+b"\n")
assert not hits and sum(left.values())==80863
assert left["INTERSECTION_DATA.values|f"]==71232 and left["ATTRIB_DEF.next|p"]==5936
print(json.dumps(dict(prior=84247,remaining=80863,frames=289,removedByExperiment=counts,
                      remainingByDeclaredField=left,priorSHA256=old["residualSHA256"],
                      deltas=deltas,residualSHA256=sha256(new).hexdigest()),sort_keys=True,separators=(",",":")))
if len(sys.argv)==3:
    with Path(sys.argv[2]).open("xb") as f:f.write(new)
