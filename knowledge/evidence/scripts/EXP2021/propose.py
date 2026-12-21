from collections import Counter,defaultdict
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,sys

s=Path(sys.argv[1]);d=Path(__file__).resolve().parent
def read(n):return json.loads((d/n).read_bytes())
a=read("older-original.json");b=read("width231-original.json")
netold=read("older-net.json");netnew=json.loads((s/"EXP2014/net.json").read_bytes())
assert a["counts"]["jointHistoryPairs"]==56 and b["counts"]["sameEntry"]==161
assert netold["counts"]["jointHistoryPairs"]==430 and netnew["counts"]["sameEntry"]==335
assert b["counts"]["literalFramed"]==165 and netnew["counts"]["literalFramed"]==351
assert not any(a["counts"][k] or netold["counts"][k]for k in ("shiftedPairs","alternateCanonicalPairs"))
assert not any(b["counts"][k] or netnew["counts"][k]for k in ("displacedReleaseHits","displacedBuildHits","swappedHistoryHits"))
witnesses=[]
for h,i,c,a0,z,w,o,hits,*_ in a["rows"]:
    assert z-a0==w and hits and w in (199,203,223) and o==(87 if w==223 else 83)
    witnesses.append((h,i,c,a0,z,w,o,hits))
for h,i,c,a0,z,is_current,hits,*_ in b["rows"]:
    assert z-a0==231
    witnesses.append((h,i,c,a0,z,231,87,hits))
assert len({(h,i)for h,i,*_ in witnesses})==len(witnesses)==221
sp=spec_from_file_location("prior",s/"EXP1702/coverage.py")
A=module_from_spec(sp)
sp.loader.exec_module(A)
want={(h[:8],i)for h,i,*_ in witnesses}
sizes={(h[:8],i):z for h,q in A.read(186,"atlas").items()
       for i,(k,z,m)in enumerate(q[-1])if (h[:8],i)in want and k=="Config-N"}
carry={(h,i):r for h,i,r in A.read(186,"ledger")if (h,i)in want}
assert set(carry)==set(sizes)==want
for n in A.ATLAS_DELTAS:
    for h,i,j,r in A.checked(n,"delta"):
        if j is None and (h,i)in want:
            carry[h,i]=A.merge(carry[h,i],r,sizes[h,i])
for h,i,j,r in json.loads((s/"EXP2014/delta.json").read_bytes()):
    assert j is None
    if (h,i)in want:
        carry[h,i]=A.merge(carry[h,i],r,sizes[h,i])
D=defaultdict(list);C=Counter();labels=Counter()
for h,i,c,a0,z,w,o,hits in witnesses:
    k=h[:8],i
    assert z==sizes[k]
    checks=[(a0,a0+28,"literalDeclaration")]
    if hits:
        checks.extend([(a0+o,a0+o+4,"checkedHistoryReleaseLE32"),
                       (a0+o+12,a0+o+15,"checkedHistoryBuildDateLowLE24"),
                       (a0+o+15,a0+o+16,"checkedHistoryBuildDateHighLiteralZero")])
    for x,y,label in checks:
        K=tuple(k2 for lo,hi,k2,*_ in carry[k]if lo<y and x<hi)
        assert K
        if K!=("outside",):
            C[w,label,"preserved"]+=1
            labels.update(K)
            continue
        assert any(lo<=x<y<=hi and k2=="outside"for lo,hi,k2,*_ in carry[k])
        C[w,label,"new"]+=1
        D[k].append([x,y,"explodedViewManager."+label,2021,"outside"])
delta=[[h,i,None,sorted(r)]for (h,i),r in sorted(D.items())]
assert all(x[1]<=y[0]for _,_,_,r in delta for x,y in zip(r,r[1:]))
actual=sum(y-x for h,i,j,r in delta for x,y,*_ in r)
assert actual==2368
p=Path(sys.argv[2]);p.write_text(json.dumps(delta,separators=(",",":"))+"\n")
prev=s/"EXP2014/counts.json";previous=json.loads(prev.read_bytes())
nf={x[0] for x in netold["rows"]+netnew["rows"]}
print(json.dumps(dict(priorCountsSHA256=sha256(prev.read_bytes()).hexdigest(),deltaSHA256=sha256(p.read_bytes()).hexdigest(),
    newExtractedBytes=actual,by=[[list(k),v]for k,v in sorted(C.items())],preservedLabels=labels,
    originalWidthForms=sorted(Counter(r[5]for r in witnesses).items()),
    originalPairMatches=217,originalEarlierOnly=a["counts"]["earlierOnly"]+b["counts"]["earlierOnly"],
    independentNetFiles=len(nf),independentNetWidthForms=sorted(Counter([r[5]for r in netold["rows"]]+[231]*len(netnew["rows"])).items()),
    independentNetPairMatches=765,independentNetEarlierOnly=netold["counts"]["earlierOnly"]+netnew["counts"]["earlierOnly"],
    remainingConfigN=previous["remainingConfigN"]-actual,remainingResolvedFeatures=previous["remainingResolvedFeatures"],
    remainingBytes=dict(extracted=previous["remainingBytes"]["extracted"]-actual,expanded=previous["remainingBytes"]["expanded"])),
    sort_keys=True,separators=(",",":")))
