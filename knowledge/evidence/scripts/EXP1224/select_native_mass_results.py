"""Keep measured mass values only where their independent native checks pass."""
from collections import Counter
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parent.parent


def measured(r):
    return all(r.get(t) is not None for t in ("centroidResidual","volumeRelative","areaRelative"))


def agrees(r):
    if not measured(r):
        return False
    return (all(r[t]<=1e-9 for t in ("centroidResidual","volumeRelative","areaRelative"))
            and all(not x["significant"] or x["relative"] is not None and x["relative"]<=1e-8
                    for x in r["normalizedTensor"]))


def main(candidates,native,path):
    records=json.loads(candidates.read_bytes())
    Q={(r["file"],r["config"],r["at"]):r for r in records["rows"]}
    known=json.loads(lzma.decompress((BASE/"EXP1118"/"original-core-copy-offsets.json.xz").read_bytes()))
    K={(r["file"],r["config"],r["at"]) for r in known["rows"]}
    counts=Counter()
    rows=[]
    for r in json.loads(native.read_bytes()):
        key=r["file"],r["config"],r["at"]
        q=Q[key]
        if q["shift"]:
            counts["shiftedCompared"]+=measured(r)
            counts["shiftedMatch"]+=agrees(r)
            continue
        counts["positivePrefix"]+=1
        if not measured(r):
            counts["unsupported"]+=1
            continue
        counts["measured"]+=1
        ok=agrees(r)
        counts["matched"]+=ok
        counts["matchedNoIdentity"]+=ok and not q["identity"]
        counts["matchedPriorKnown"]+=ok and key in K
        rows.append(dict(**q,passes=ok,priorKnown=key in K,
                         centroidResidual=r["centroidResidual"],volumeRelative=r["volumeRelative"],
                         areaRelative=r["areaRelative"],normalizedTensor=r["normalizedTensor"]))
    path.write_text(json.dumps(dict(counts=counts,scope=records["counts"],rows=sorted(
        rows,key=lambda q:(q["file"],q["config"],q["at"]))),sort_keys=True,separators=(",",":"))+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
