"""Fit one tolerance scale on the training bodies before scoring the holdout."""
from pathlib import Path
from collections import defaultdict
import json
import sys


def key(r):
    return r["part"],r["partition"],r["body"],r["writer"]


def load(p):
    return json.loads(p.read_bytes())


def main(native, intervals):
    geometry={key(r):r for r in load(native)["rows"]}
    groups=defaultdict(list)
    for q in load(intervals)["cases"]:
        if (G:=geometry.get(key(q))) is None:
            continue
        bounds=[(n,a,z) for m,n,a,z in q["intervals"] if m==1 and n in (12,24) and z-a>1e-15]
        assert bounds
        split="train" if int(q["part"][0],16)<8 else "heldout"
        factors=G["scales"]
        for kind,D in factors.items():
            group=dict(case=key(q),split=split,bounds=[(n,a/D,z/D) for n,a,z in bounds])
            groups[kind].append(group)
            if kind in ("savedDiagonal","corners/diag") and "analyticBoundary/diag" in factors:
                groups[kind+"/matchedAnalyticCases"].append(group)

    def fits(x,v,floor):
        return any(a<=x<z for n,a,z in v if floor is None or n==floor)

    out=[]
    for k,rows in sorted(groups.items()):
        train=[r for r in rows if r["split"]=="train"]
        test=[r for r in rows if r["split"]=="heldout"]
        for floor in (None,12,24):
            points=sorted({a for r in train for n,a,z in r["bounds"] if floor is None or n==floor})
            if not points:
                continue
            hits,factor=max(((sum(fits(x,r["bounds"],floor) for r in train),x) for x in points),
                            key=lambda p:(p[0],-p[1]))
            out.append(dict(scale=k,floor=floor,factor=factor,trainHits=hits,trainCount=len(train),
                            holdoutHits=sum(fits(factor,r["bounds"],floor) for r in test),holdoutCount=len(test)))
    print(json.dumps(out,sort_keys=True,indent=1))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
