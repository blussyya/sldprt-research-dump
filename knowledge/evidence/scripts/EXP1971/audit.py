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

prior,priorHash=read(1965,"inventory.json")
cohort,proofHash=read(1970,"proof.json")
assert len(cohort)==3
seen={r["fileSHA256"]for r in prior["solids"]+prior["sheets"]}
state=[]
for r in cohort:
    assert r["h"] not in seen
    seen.add(r["h"])
    assert r["config"]==0 and r["cfg"]["active"]==r["cfg"]["stamps"]==[0] and r["cfg"]["managerRosterAgrees"]
    assert r["body"]==2 and r["nativeMember"]==r["top"]["typedBodyType"]==1
    assert not r["top"]["failures"] and r["top"]["vertices"]==0
    d=r["analyticDomain"]
    if d["status"]=="saved whole ring disagrees with owned analytic support":
        assert r["h"].startswith("495c9dda") and d["edge"]==120
        assert d["circleMinusCylinderSign"]==1 and d["signedCapDistance"]==-1
        continue
    assert d["status"]=="exact native circular plate with disjoint parallel through-bores"
    n=d["bores"]
    assert (n,r["code"])in {(6,13000),(7,6000)}
    assert len(r["faces"])==n+3 and r["top"]["edges"]==2*(n+1)
    assert len(d["matchedAxialWalls"])==n+1
    state.append(dict(fileSHA256=r["h"],config=0,saveCode=r["code"],
                      nativeBody=dict(index=2,selector="sourceProofBodyIndex"),corpus="net",
                      family=f"circular plate with {n} disjoint through-bores",faceCount=len(r["faces"]),
                      wholeProof="EXP1970",sourceStreamSHA256=r["stream"],expandedSourceSHA256=r["expanded"],
                      thicknessSquaredSHA256=d["intrinsicComponentDigests"]["thicknessSquared"],
                      checkedMethods=["EXP1970 count-derived cap containment, pairing and native side walls"]))
assert len(state)==2 and state[0]["thicknessSquaredSHA256"]!=state[1]["thicknessSquaredSHA256"]
solids=[*prior["solids"],*state]
summary=dict(prior["solidSummary"],bodies=len(solids),files=len({r["fileSHA256"]for r in solids}),
             bodiesByCorpus=dict(Counter(r["corpus"]for r in solids)),saveCodes=sorted({r["saveCode"]for r in solids}),
             knownSourceBodyIndices=sum("index" in r["nativeBody"]for r in solids),
             familyCounts=[[*k,n]for k,n in sorted(Counter((r["family"],r["corpus"],r["wholeProof"])for r in solids).items())])
assert prior["solidSummary"]["bodies"]==122 and prior["solidSummary"]["files"]==120
assert summary["bodies"]==124 and summary["files"]==122 and len(summary["saveCodes"])==19
assert summary["bodiesByCorpus"]=={"independentPublic":2,"net":71,"original":51} and len(prior["sheets"])==15
out=dict(prior,solids=solids,solidSummary=summary,additionalSourceCases=[*prior["additionalSourceCases"],*state],
         inputs={"EXP1965/inventory.json":priorHash,"EXP1970/proof.json":proofHash})
print(json.dumps(out,sort_keys=True,separators=(",",":")))
