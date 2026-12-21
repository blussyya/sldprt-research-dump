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
prior,base=read(1999,"inventory.json")
rows,proof=read(2005,"proof.json")
r,=rows
assert r["h"]not in {x["fileSHA256"]for x in prior["solids"]+prior["sheets"]}
assert r["code"]==10000 and r["config"]==0 and r["cfg"]["active"]==r["cfg"]["stamps"]==[0]
assert r["cfg"]["managerRosterAgrees"] and r["body"]==2 and r["nativeMember"]==r["top"]["typedBodyType"]==1
assert not r["top"]["failures"] and r["top"]["regions"]==r["top"]["shells"]==2
assert r["top"]["edges"]==38 and r["top"]["vertices"]==8
assert Counter(f["surface"]for f in r["faces"])=={"plane":10,"cylinder":13}
shape=r["analyticDomain"]
assert shape["status"]=="exact rectangular plate with nine disjoint through-bores and four internal annular shoulders"
assert shape["swappedShoulderSignRejected"] and shape["terminalCaps"]==[111,36]
assert len(shape["sideProof"])==4 and len(shape["chainProof"])==9
assert sum(len(c["walls"])for c in shape["chainProof"])==13
assert sorted(x[0]for c in shape["chainProof"]for x in c["shoulders"])==[215,222,270,302]
assert shape["strictContainment"]=={"holeEnvelopes":9,"distinctEnvelopePairs":36}
add=dict(fileSHA256=r["h"],config=0,saveCode=r["code"],nativeBody=dict(index=2,selector="sourceProofBodyIndex"),
         corpus="net",family="rectangular plate with nine through-bores and four annular shoulders",
         faceCount=len(r["faces"]),wholeProof="EXP2005",sourceStreamSHA256=r["stream"],
         expandedSourceSHA256=r["expanded"],
         checkedMethods=["EXP2005 exact stepped-bore rings, shoulder orientations and disjoint bore envelopes"])
solids=[*prior["solids"],add]
summary=dict(prior["solidSummary"],bodies=len(solids),files=len({x["fileSHA256"]for x in solids}),
    bodiesByCorpus=dict(Counter(x["corpus"]for x in solids)),saveCodes=sorted({x["saveCode"]for x in solids}),
    knownSourceBodyIndices=sum("index"in x["nativeBody"]for x in solids),
    familyCounts=[[*k,n]for k,n in sorted(Counter((x["family"],x["corpus"],x["wholeProof"])for x in solids).items())])
assert prior["solidSummary"]["bodies"]==126 and prior["solidSummary"]["files"]==124
assert summary["bodies"]==127 and summary["files"]==125 and len(summary["saveCodes"])==19
assert summary["bodiesByCorpus"]=={"independentPublic":2,"net":74,"original":51} and len(prior["sheets"])==15
out=dict(prior,solids=solids,solidSummary=summary,additionalSourceCases=[*prior["additionalSourceCases"],add],
         inputs={"EXP1999/inventory.json":base,"EXP2005/proof.json":proof})
print(json.dumps(out,sort_keys=True,separators=(",",":")))
