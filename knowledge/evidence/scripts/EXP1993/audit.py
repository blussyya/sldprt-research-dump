from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

s=Path(sys.argv[1])
def read(exp,name):
    p=s/f"EXP{exp}"
    manifest={n:h for h,n in (r.split(maxsplit=1)for r in (p/"SHA256SUMS").read_text().splitlines())}
    b=(p/name).read_bytes()
    digest=sha256(b).hexdigest()
    assert manifest[name]==digest
    return json.loads(b),digest
prior,base=read(1971,"inventory.json")
rows,proof=read(1992,"proof.json")
r,=rows
assert r["h"]not in {x["fileSHA256"]for x in prior["solids"]+prior["sheets"]}
assert r["code"]==13000 and r["config"]==0 and r["cfg"]["active"]==r["cfg"]["stamps"]==[0]
assert r["cfg"]["managerRosterAgrees"] and r["body"]==2 and r["nativeMember"]==r["top"]["typedBodyType"]==1
assert not r["top"]["failures"] and r["top"]["regions"]==r["top"]["shells"]==2
assert r["top"]["edges"]==12 and r["top"]["vertices"]==0
assert Counter(f["surface"]for f in r["faces"])=={"plane":5,"cylinder":6}
shape=r["analyticDomain"]
assert shape["status"]=="exact native parallel cylindrical tiers with complete oriented multi-loop caps"
assert shape["oppositeCapSignControlRefused"] and len(shape["positiveAreaConnections"])==7
assert list(map(len,shape["slabWalls"]))==[1,1,3,1]
assert sorted(len(c[3])for z in shape["planes"]for c in z["caps"])==[0,0,1,3,3]
add=dict(fileSHA256=r["h"],config=0,saveCode=r["code"],nativeBody=dict(index=2,selector="sourceProofBodyIndex"),
         corpus="net",family="multilevel cylindrical tiers connected by three disjoint columns",
         faceCount=len(r["faces"]),wholeProof="EXP1992",sourceStreamSHA256=r["stream"],
         expandedSourceSHA256=r["expanded"],
         checkedMethods=["EXP1992 exact occupied disk changes, reciprocal rings and connected sections"])
solids=[*prior["solids"],add]
summary=dict(prior["solidSummary"],bodies=len(solids),files=len({x["fileSHA256"]for x in solids}),
    bodiesByCorpus=dict(Counter(x["corpus"]for x in solids)),saveCodes=sorted({x["saveCode"]for x in solids}),
    knownSourceBodyIndices=sum("index"in x["nativeBody"]for x in solids),
    familyCounts=[[*k,n]for k,n in sorted(Counter((x["family"],x["corpus"],x["wholeProof"])for x in solids).items())])
assert prior["solidSummary"]["bodies"]==124 and prior["solidSummary"]["files"]==122
assert summary["bodies"]==125 and summary["files"]==123 and len(summary["saveCodes"])==19
assert summary["bodiesByCorpus"]=={"independentPublic":2,"net":72,"original":51} and len(prior["sheets"])==15
out=dict(prior,solids=solids,solidSummary=summary,additionalSourceCases=[*prior["additionalSourceCases"],add],
         inputs={"EXP1971/inventory.json":base,"EXP1992/proof.json":proof})
print(json.dumps(out,sort_keys=True,separators=(",",":")))
