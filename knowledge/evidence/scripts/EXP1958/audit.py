from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

root=Path(sys.argv[1])
def read(d,name):
    p=root/d
    manifest={f:h for h,f in (line.split(maxsplit=1) for line in (p/"SHA256SUMS").read_text().splitlines())}
    data=(p/name).read_bytes()
    h=sha256(data).hexdigest()
    assert h==manifest[name]
    return json.loads(data),h

old,oldHash=read("EXP1928","inventory.json")
new,newHash=read("EXP1954","final.json")
assert (new["code"],new["config"],new["body"],new["nativeMember"])==(3800,0,2,1)
assert new["cfg"]["why"]=="only-native-config" and new["cfg"]["ids"]==[0]
assert not new["top"]["failures"] and new["top"]["typedBodyType"]==1
assert (len(new["faces"]),new["top"]["edges"],new["top"]["vertices"])==(7,14,8)
assert new["analyticDomain"]["status"]=="exact native rounded-end prism with a circular through-hole"
assert not any(x["fileSHA256"]==new["h"] for x in old["solids"]+old["sheets"])
record=dict(fileSHA256=new["h"],config=0,saveCode=3800,nativeBody=dict(index=2,selector="sourceProofBodyIndex"),
            corpus="net",family="rounded-end prism with circular through-hole",faceCount=7,wholeProof="EXP1954",
            sourceStreamSHA256=new["stream"],expandedSourceSHA256=new["expanded"],
            checkedMethods=["EXP1954 actual source topology and exact caps, walls and bore"])
solids=[*old["solids"],record]
assert old["solidSummary"]["bodies"]==118 and old["solidSummary"]["files"]==116
summary=dict(old["solidSummary"],bodies=len(solids),files=len({r["fileSHA256"] for r in solids}),
             bodiesByCorpus=dict(Counter(r["corpus"] for r in solids)),saveCodes=sorted({r["saveCode"] for r in solids}),
             knownSourceBodyIndices=sum("index" in r["nativeBody"] for r in solids),
             familyCounts=[[*k,n] for k,n in sorted(Counter((r["family"],r["corpus"],r["wholeProof"]) for r in solids).items())])
assert summary["bodies"]==119 and summary["files"]==117
assert summary["bodiesByCorpus"]=={"net":66,"original":51,"independentPublic":2}
assert len(summary["saveCodes"])==19 and len(old["sheets"])==15
result=dict(old,solids=solids,solidSummary=summary,additionalSourceCases=[*old["additionalSourceCases"],record],
            inputs={"EXP1928/inventory.json":oldHash,"EXP1954/final.json":newHash})
print(json.dumps(result,sort_keys=True,separators=(",",":")))
