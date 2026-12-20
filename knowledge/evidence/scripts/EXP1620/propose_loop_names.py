"""Replace only outside or explicitly unknown words backed by native copies."""
import json
from pathlib import Path
import sys

native, atlas = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
ledger={(h,i):ranges for h,i,ranges in atlas}
out=[]
outside=unknown=0
for row in native:
    results=row["results"][2]
    assert all(not any(q["counts"]["face"]) for n, probe in enumerate(row["results"]) if n!=2 for q in probe)
    assert all(not any(q["counts"]["edge"]) for q in results)
    both=[q for q in results if all(
        len([m for m in v if m[2]==0 and m[3]==7 and m[4] and m[5]])==1 for v in q["matchedFaces"])]
    assert both
    assert all(not q["full"] for q in results)
    for at,*_ in row["keys"]:
        for off,role in zip((8,12,16,20,24),("featureId","savedSecond","nativeWord5","nativeWord6","nativeWord7")):
            lo=at+off
            a,b,old=next(q for q in ledger[row["file"],row["stream"]] if q[0]<=lo<q[1])
            assert lo+4<=b
            if old=="outside":
                outside+=4
            elif "Unknown" in old:
                unknown+=4
            else:
                continue
            out.append([row["file"],row["stream"],row["code"],lo,lo+4,"loopFaceName."+role,old])
assert (outside,unknown)==(16,76)
print(json.dumps({"outsideBytes":outside,"refinedUnknownBytes":unknown,"ranges":out},sort_keys=True,separators=(",",":")))
