from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

root=Path(sys.argv[1])
def read(exp,name):
    p=root/f"EXP{exp}"
    sums={f:h for h,f in (l.split(maxsplit=1)for l in (p/"SHA256SUMS").read_text().splitlines())}
    b=(p/name).read_bytes();h=sha256(b).hexdigest()
    assert sums[name]==h
    return json.loads(b),h

old,prior=read(1962,"inventory.json")
out=[];seen={r["fileSHA256"] for r in old["solids"]+old["sheets"]}
inputs={"EXP1962/inventory.json":prior}
for name,code in [("final.json",10000),("comparison.json",9000)]:
    new,h=read(1964,name)
    inputs["EXP1964/"+name]=h
    assert new["h"] not in seen
    seen.add(new["h"])
    assert (new["code"],new["config"],new["body"],new["nativeMember"])==(code,0,2,1)
    assert new["cfg"]["active"]==new["cfg"]["stamps"]==new["cfg"]["ids"]==[0] and new["cfg"]["managerRosterAgrees"]
    assert new["top"]["typedBodyType"]==1 and not new["top"]["failures"]
    assert (len(new["faces"]),new["top"]["edges"],new["top"]["vertices"])==(7,10,0)
    v=new["analyticDomain"]
    assert v["status"]=="exact native circular plate with four disjoint parallel through-bores"
    assert len(v["matchedAxialWalls"])==5
    out.append(dict(fileSHA256=new["h"],config=0,saveCode=code,
                    nativeBody=dict(index=2,selector="sourceProofBodyIndex"),
                    corpus="net",family="circular plate with four disjoint through-bores",faceCount=7,wholeProof="EXP1964",
                    sourceStreamSHA256=new["stream"],expandedSourceSHA256=new["expanded"],
                    thicknessSquaredSHA256=v["intrinsicComponentDigests"]["thicknessSquared"],
                    checkedMethods=["EXP1964 literal nested cap rings and five exact paired cylindrical bands"]))
assert out[0]["thicknessSquaredSHA256"]!=out[1]["thicknessSquaredSHA256"]
assert old["solidSummary"]["bodies"]==120 and old["solidSummary"]["files"]==118
solids=[*old["solids"],*out]
summary=dict(old["solidSummary"],bodies=len(solids),files=len({r["fileSHA256"] for r in solids}),
             bodiesByCorpus=dict(Counter(r["corpus"] for r in solids)),saveCodes=sorted({r["saveCode"] for r in solids}),
             knownSourceBodyIndices=sum("index" in r["nativeBody"] for r in solids),
             familyCounts=[[*k,n] for k,n in sorted(Counter((r["family"],r["corpus"],r["wholeProof"]) for r in solids).items())])
assert summary["bodies"]==122 and summary["files"]==120 and len(summary["saveCodes"])==19
assert summary["bodiesByCorpus"]=={"net":69,"original":51,"independentPublic":2} and len(old["sheets"])==15
result=dict(old,solids=solids,solidSummary=summary,additionalSourceCases=[*old["additionalSourceCases"],*out],inputs=inputs)
print(json.dumps(result,sort_keys=True,separators=(",",":")))
