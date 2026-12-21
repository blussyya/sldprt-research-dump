from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1])
def field(d,f):
    base=s/d
    manifest={p:h for h,p in (l.split(maxsplit=1) for l in (base/"SHA256SUMS").read_text().splitlines())}
    buf=(base/f).read_bytes()
    assert sha256(buf).hexdigest()==manifest[f]
    return lzma.decompress(buf) if f.endswith(".xz") else buf

raw=field("EXP1933","residual.ndjson.xz")
expected=sha256(raw).hexdigest()
assert expected=="676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64"
scopes={}; ledger=[]
for h,i,j,rr in map(json.loads,raw.splitlines()):
    k=h[:8],i,j
    assert k not in scopes
    assert all(x[1]<=y[0] for x,y in zip(rr,rr[1:]))
    scopes[k]={(a,z):(l,t)for a,z,l,t in rr}
    ledger.append((h,i,j,k,rr))
assert len(ledger)==289 and sum(z-a for v in scopes.values() for a,z in v)==88096
roles={"localPointerList.fingerIndexBE32":("LIST.finger_index","d"),
       "localPointerList.notransmitLogical":("LIST.notransmit","l"),
       "localPointerListBlock.indexMapOffsetBE32":("POINTER_LIS_BLOCK.index_map_offset","d")}
counts=Counter()
taken={}
deltas={}
for exp,name in [(1955,"delta.json"),(1957,"delta.json.xz")]:
    b=field(f"EXP{exp}",name);deltas[str(exp)]=sha256(b).hexdigest()
    for h,i,j,rr in json.loads(b):
        k=h,i,j
        assert k in scopes
        for a,z,lab,n,prior in rr:
            assert exp==n and prior=="plain" and (k,a,z) not in taken
            q=scopes[k].pop((a,z))
            assert q==(("ATTRIB_DEF.next","p") if exp==1955 else roles[lab])
            taken[k,a,z]=n;counts[exp]+=z-a
assert counts=={1955:1248,1957:2601}
out=bytearray()
left=Counter()
for h,i,j,k,rr in ledger:
    residue=[r for r in rr if (k,r[0],r[1]) not in taken]
    assert len(residue)==len(scopes[k])
    for a,z,l,t in residue:left[l+"|"+t]+=z-a
    out.extend(json.dumps([h,i,j,residue],separators=(",",":")).encode()+b"\n")
assert sum(left.values())==84247 and left["ATTRIB_DEF.next|p"]==5936 and left["INTERSECTION_DATA.values|f"]==71280
print(json.dumps(dict(prior=88096,remaining=84247,frames=289,removedByExperiment=counts,
                      remainingByDeclaredField=left,priorSHA256=expected,deltas=deltas,
                      residualSHA256=sha256(out).hexdigest()),sort_keys=True,separators=(",",":")))
if len(sys.argv)==3:
    with Path(sys.argv[2]).open("xb") as f:f.write(out)
