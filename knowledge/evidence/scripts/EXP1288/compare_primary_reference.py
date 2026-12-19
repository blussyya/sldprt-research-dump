"""Check separate STEP solid counts against the frozen primary-head read."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

frozen = json.loads(Path(sys.argv[1]).read_bytes())
prior = json.loads(gzip.decompress(Path(sys.argv[2]).read_bytes()))
step = {row[1]: row for row in prior}
parts = []
totals = {}
for r in frozen:
    c = totals.setdefault(r["cohort"], Counter())
    p = r["bodySets"]
    g = p.get("graph", {}).get("native")
    c["files"] += 1
    c["selected"] += r["selection"]["selected"] is not None
    c["xmlUnique"] += r["xmlId"] is not None
    c["xmlAgrees"] += r["xmlId"] is not None and r["xmlId"] == r["selection"]["selected"]
    c["nativeBuilt"] += g is not None
    c["primaryWithFaces"] += p.get("head", {}).get("faces", 0) > 0
    c["primaryFaces"] += p.get("head", {}).get("faces", 0)
    c["primaryFaceBodies"] += sum(b["faces"] > 0 for b in p.get("head", {}).get("bodies", []))
    c["primaryMarkedFaceBodies"] += sum(b["faces"] > 0 and b["member"] == 1 for b in p.get("head", {}).get("bodies", []))
    c["primaryExcludedFaceBodies"] += sum(b["faces"] > 0 and b["member"] == 0 for b in p.get("head", {}).get("bodies", []))
    c["ghostFaceBodies"] += sum(b["faces"] > 0 for b in p.get("ghost", {}).get("bodies", []))
    c["ghostSolidFaceBodies"] += sum(b["faces"] > 0 and b["type"] == "solid" for b in p.get("ghost", {}).get("bodies", []))
    c["ghostFaces"] += p.get("ghost", {}).get("faces", 0)
    if g:
        c["allEqualsMembershipGraph"] += g == p["graph"]["all"]
        c["explicitEqualsMembershipGraph"] += g == p["graph"]["explicit"]
    q = step.get(r["sha"])
    if q is None:
        continue
    assert q[2] == r["code"]
    c["pairedRows"] += 1
    if not q[9] or q[10] != [True, True] or q[11][0] < 1:
        continue
    previous_solids, previous_brep_solids = q[11]
    valid_pair = previous_solids == previous_brep_solids
    strict = valid_pair and q[15] <= 1e-5 and max(q[16], q[17]) <= 1e-8
    relaxed = valid_pair and q[15] <= 1e-3 and max(q[16], q[17]) <= 1e-4
    ours = g["solid"] if g else None
    c["validReferencePairsWithNonzeroSolid"] += 1
    c["sameReferenceSolidCount"] += ours == previous_solids
    c["strictPriorPairs"] += strict
    c["strictSameReferenceSolidCount"] += strict and ours == previous_solids
    c["relaxedPriorPairs"] += relaxed
    c["relaxedSameReferenceSolidCount"] += relaxed and ours == previous_solids
    parts.append({
        "sha": r["sha"], "code": r["code"], "referenceSolids": previous_solids,
        "previousNativeStepSolids": previous_brep_solids, "currentNativeSolidCount": ours,
        "currentHeadFaces": g["faces"] if g else None, "priorNativeHeadFaces": q[7],
        "priorStrictFromStoredErrors": strict, "priorRelaxedFromStoredErrors": relaxed,
    })
assert totals["Net"]["pairedRows"] == 1000
print(json.dumps({"cohorts": totals, "partCounts": parts}, indent=2))
