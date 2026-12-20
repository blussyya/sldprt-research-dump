"""Propose only checked direction vectors and their radial coefficient fields."""
from collections import defaultdict
from pathlib import Path
import json
import sys

proof, scope = map(Path, sys.argv[1:3])
gaps = {(h,i,c,a):z for g in json.loads(scope.read_text()) for h,i,c,a,z in g["rows"]}
out = defaultdict(list)
for row in json.loads(proof.read_text())["rows"]:
    if not (row["passed"] and row["checkedChord"]):
        continue
    h,i,c,a,p = [row[k] for k in ("file","stream","code","start","directionsAt")]
    spans = [[p,p+24,"angularTopology.firstStoredRayUnitDirectionF64"],
             [p+24,p+48,"angularTopology.secondStoredRayUnitDirectionF64"]]
    m = row["magnitudes"]
    assert m is not None
    assert sum(e is not None and e<=1e-9 for e in m["errorsMetres"]) == 1
    for j, pos in enumerate(m["offsets"], 1):
        spans.append([pos,pos+8,"angularTopology.ray"+str(j)+"SignedCoefficientMetresF64"])
    assert all(a <= x < y <= gaps[h,i,c,a] for x,y,_ in spans)
    out[h[:8],i,c].extend(spans)
print(json.dumps([[*k,sorted(v)] for k,v in sorted(out.items())],separators=(",",":")))
