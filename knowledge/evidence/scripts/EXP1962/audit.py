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

old,oldHash=read("EXP1958","inventory.json")
new,newHash=read("EXP1960","final.json")
assert (new["code"],new["config"],new["body"],new["nativeMember"])==(10000,0,2,1)
assert new["cfg"]["why"]=="flag" and new["cfg"]["ids"]==[0] and new["cfg"]["active"]==new["cfg"]["stamps"]==[0] and new["cfg"]["managerRosterAgrees"]
assert not new["top"]["failures"] and new["top"]["typedBodyType"]==1
assert (len(new["faces"]),new["top"]["edges"],new["top"]["vertices"])==(10,24,16)
assert new["analyticDomain"]["status"]=="exact native stadium extrusion with a stadium through-slot"
assert not any(x["fileSHA256"]==new["h"] for x in old["solids"]+old["sheets"])
record=dict(fileSHA256=new["h"],config=0,saveCode=10000,nativeBody=dict(index=2,selector="sourceProofBodyIndex"),
            corpus="net",family="stadium extrusion with stadium through-slot",faceCount=10,wholeProof="EXP1960",
            sourceStreamSHA256=new["stream"],expandedSourceSHA256=new["expanded"],
            checkedMethods=["EXP1960 actual source topology, finite caps and nested analytic boundaries"])
solids=[*old["solids"],record]
assert old["solidSummary"]["bodies"]==119 and old["solidSummary"]["files"]==117
summary=dict(old["solidSummary"],bodies=len(solids),files=len({r["fileSHA256"] for r in solids}),
             bodiesByCorpus=dict(Counter(r["corpus"] for r in solids)),saveCodes=sorted({r["saveCode"] for r in solids}),
             knownSourceBodyIndices=sum("index" in r["nativeBody"] for r in solids),
             familyCounts=[[*k,n] for k,n in sorted(Counter((r["family"],r["corpus"],r["wholeProof"]) for r in solids).items())])
assert summary["bodies"]==120 and summary["files"]==118
assert summary["bodiesByCorpus"]=={"net":67,"original":51,"independentPublic":2}
assert len(summary["saveCodes"])==19 and len(old["sheets"])==15
result=dict(old,solids=solids,solidSummary=summary,additionalSourceCases=[*old["additionalSourceCases"],record],
            inputs={"EXP1958/inventory.json":oldHash,"EXP1960/final.json":newHash})
print(json.dumps(result,sort_keys=True,separators=(",",":")))
