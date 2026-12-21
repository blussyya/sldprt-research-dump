from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

p=Path(sys.argv[1]);orig,net=(json.loads(Path(f).read_bytes()) for f in sys.argv[2:4])
base=lzma.decompress((p/"EXP1963/residual.ndjson.xz").read_bytes())
prior=sha256(base).hexdigest()
assert prior=="ca1d91a0cfedd48752c55aea893902598c3a26429a543323559aa0ac36278907"
old=json.loads((p/"EXP1963/counts.json").read_bytes())
assert old["residualSHA256"]==prior and old["remaining"]==80863
role={"attributes_groups":"localRegion.attributesGroupsLiteralNull",
      "frame":"localRegion.schemaFrameSlotLiteralNull"}
source={};summary={}
for mode,data in (("original",orig),("net",net)):
    c=Counter();codes=set();sourceIdentities=set()
    for r in data:
        assert not r.get("refusal")
        ident=r["h"],r["stream"],r["frame"]
        assert ident not in sourceIdentities
        sourceIdentities.add(ident);codes.add(r["code"])
        recorded={}
        for node,body,owned,typ,shell,incoming,fields in r["regions"]:
            c["regions"]+=1
            c["region type "+str(typ)]+=1
            if owned:c["reciprocal BODY roster"]+=1
            if incoming:c["incoming ATTRIBUTE.owner"]+=1
            for k,a,z,v,shift in fields:
                assert k in role
                c[k+":"+v]+=1
                c[k+" shifted coincidences"]+=len(shift)
                if owned and v=="literal null":
                    assert z-a==2 and (a,z) not in recorded
                    recorded[a,z]=k
        if mode=="original":
            source[ident]=recorded
    summary[mode]=dict(counts=c,frames=len(data),codes=sorted(codes))
removed=Counter()
delta=[]
for h,i,j,rr in map(json.loads,base.splitlines()):
    key=h,i,j
    picks=source.pop(key)
    rows=[]
    for a,z,l,t in rr:
        if not (l.startswith("REGION.") and l[7:] in role):
            assert (a,z) not in picks
            continue
        name=picks.pop((a,z))
        assert l=="REGION."+name and t=="p"
        removed[name]+=z-a
        rows.append([a,z,role[name],1968,"plain"])
    assert not picks
    if rows:delta.append([h[:8],i,j,rows])
assert not source and removed=={"attributes_groups":996,"frame":292}
b=canonical(delta)+b"\n"
summary.update(deltaSHA256=sha256(b).hexdigest(),priorSHA256=prior,added=sum(removed.values()),
               addedByDeclaredField=removed,expectedSingleDeltaResidual=80863-sum(removed.values()))
print(canonical(summary).decode())
if len(sys.argv)==5:
    with Path(sys.argv[4]).open("xb") as f:f.write(lzma.compress(b))
