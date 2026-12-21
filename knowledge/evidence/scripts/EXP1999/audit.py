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
prior,base=read(1993,"inventory.json")
rows,proof=read(1997,"proof.json")
r,=rows
assert r["h"]not in {x["fileSHA256"]for x in prior["solids"]+prior["sheets"]}
assert r["code"]==9000 and r["config"]==0 and r["cfg"]["active"]==r["cfg"]["stamps"]==[0]
assert r["cfg"]["managerRosterAgrees"] and r["body"]==2 and r["nativeMember"]==r["top"]["typedBodyType"]==1
assert not r["top"]["failures"] and r["top"]["regions"]==r["top"]["shells"]==2
assert r["top"]["edges"]==44 and r["top"]["vertices"]==24
assert Counter(f["surface"]for f in r["faces"])=={"plane":16,"cylinder":4}
shape=r["analyticDomain"]
assert shape["status"]=="exact rectangular plate with four bores and two separately bounded rectangular projections"
assert shape["oppositeCapSignRefused"] and len(shape["wrongTerminalPairRejected"])==2
assert list(map(len,shape["bands"]))==[4,4,4]
assert len(shape["matchedBores"])==4 and len(shape["connections"])==2
assert shape["strictContainment"]=={"bores":4,"borePairs":6,"rectangles":2,"rectanglePairs":1,"rectangleBorePairs":8}
add=dict(fileSHA256=r["h"],config=0,saveCode=r["code"],nativeBody=dict(index=2,selector="sourceProofBodyIndex"),
         corpus="net",family="four-bore rectangular plate with two separate rectangular projections",
         faceCount=len(r["faces"]),wholeProof="EXP1997",sourceStreamSHA256=r["stream"],
         expandedSourceSHA256=r["expanded"],
         checkedMethods=["EXP1997 reciprocal native loops, translated wall pairing and positive cross-family separation"])
solids=[*prior["solids"],add]
summary=dict(prior["solidSummary"],bodies=len(solids),files=len({x["fileSHA256"]for x in solids}),
    bodiesByCorpus=dict(Counter(x["corpus"]for x in solids)),saveCodes=sorted({x["saveCode"]for x in solids}),
    knownSourceBodyIndices=sum("index"in x["nativeBody"]for x in solids),
    familyCounts=[[*k,n]for k,n in sorted(Counter((x["family"],x["corpus"],x["wholeProof"])for x in solids).items())])
assert prior["solidSummary"]["bodies"]==125 and prior["solidSummary"]["files"]==123
assert summary["bodies"]==126 and summary["files"]==124 and len(summary["saveCodes"])==19
assert summary["bodiesByCorpus"]=={"independentPublic":2,"net":73,"original":51} and len(prior["sheets"])==15
out=dict(prior,solids=solids,solidSummary=summary,additionalSourceCases=[*prior["additionalSourceCases"],add],
         inputs={"EXP1993/inventory.json":base,"EXP1997/proof.json":proof})
print(json.dumps(out,sort_keys=True,separators=(",",":")))
