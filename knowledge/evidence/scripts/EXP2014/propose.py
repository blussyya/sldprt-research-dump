from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1]);d=Path(__file__).resolve().parent
scope={(h,i,c,a,z)for h,i,c,a,z,*_ in json.loads((d/"scope.json").read_bytes())["rows"]}
assert len(scope)==77
a=json.loads((d/"original.json").read_bytes())
b=json.loads((d/"net.json").read_bytes())
assert a["counts"]["sameEntry"]==76 and a["counts"]["earlierOnly"]==9
assert b["counts"]["sameEntry"]==335 and b["counts"]["earlierOnly"]==291
for q in (a,b):
    assert all(q["counts"][k]==0 for k in ("displacedReleaseHits","displacedBuildHits","swappedHistoryHits"))
known=defaultdict(list)
for n,f in ((1908,"delta.json.xz"),(1921,"delta.json"),(1934,"delta.json"),(1941,"delta.json"),
            (1946,"delta.json"),(1990,"delta.json"),(1991,"delta.json"),(1996,"delta.json"),
            (1998,"delta.json.xz"),(2004,"delta.json.xz"),(2008,"delta.json")):
    p=s/f"EXP{n}"/f
    raw=p.read_bytes()
    if f.endswith(".xz"):raw=lzma.decompress(raw)
    for h,i,j,v in json.loads(raw):
        if j is None:known[h,i].extend((x,y)for x,y,*_ in v)
D=defaultdict(list)
for h,i,c,a,z,same,matches,latest,earlier,created,hasRelease,hasBuild,*other in a["rows"]:
    assert (h,i,c,a,z)in scope and z-a==231
    k=h[:8],i
    assert all(y<=a or z<=x for x,y in known[k])
    D[k].append([a,a+28,"explodedViewManager.literalDeclaration",2014,"outside"])
    if matches:
        assert hasRelease and hasBuild and (latest or earlier)
        D[k].extend([[a+87,a+91,"explodedViewManager.checkedHistoryReleaseLE32",2014,"outside"],
                     [a+99,a+103,"explodedViewManager.checkedHistoryBuildLE32",2014,"outside"]])
delta=[[h,i,None,sorted(spans)]for (h,i),spans in sorted(D.items())]
assert len(delta)==77
M=sum(y-x for _,_,_,spans in delta for x,y,*_ in spans)
assert M==2764
p=Path(sys.argv[2]);p.write_text(json.dumps(delta,separators=(",",":"))+"\n")
previous=s/"EXP2008/atlas.json";old=json.loads(previous.read_bytes())
print(json.dumps(dict(newExtractedBytes=M,remainingResolvedFeatures=3702752,remainingConfigN=819329-M,
    remainingBytes=dict(extracted=6670059-M,expanded=683),caseScope="ordinary terminal Config-N exploded-view manager",
    deltaSHA256=sha256(p.read_bytes()).hexdigest(),latestRFProofSHA256=sha256(previous.read_bytes()).hexdigest()),
    sort_keys=True,separators=(",",":")))
