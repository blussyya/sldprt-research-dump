"""Join native selection and display checks without including geometry."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

n = Path(sys.argv[1]).read_bytes()
v = json.loads(Path(sys.argv[2]).read_bytes())
assert sha256(n).hexdigest() == v["nativeSelectionSha"]
native = json.loads(n)
cohorts = {}
for label in ("exp160", "additional-exp750"):
    rows = [row for row in native if row["cohort"] == label]
    selected = [next((c for c in row["configurations"] if c["cfg"] == row["selection"]["selected"]), None)
                for row in rows]
    parts = [c for c in selected if c and c["variants"]["native"] and c["variants"]["native"]["faces"]]
    cohorts[label] = {
        "files": len(rows), "selectionWitnesses": Counter(row["selection"]["why"] for row in rows),
        "filesWithBodies": len(parts), "types": Counter(t for c in parts for t in c["variants"]["native"]["types"]),
        "nativeFaces": sum(c["variants"]["native"]["faces"] for c in parts),
        "markedBodies": sum(c["nativeMemberBodies"] for c in parts),
        "unmarkedBodies": sum(c["nativeUnmarkedBodies"] for c in parts),
        "bodyCount": sum(c["variants"]["native"]["bodies"] for c in parts),
        "mainRollbackSnapshots": sum(c["history"]["checkedMain"] for c in selected if c),
        "earlierOnlyFaceBodyAtoms": sum(len(c["earlierOnlyAtoms"]) for c in selected if c),
    }
assert sum(q["nativeFaces"] for q in cohorts.values()) == 1901
assert sum(q["bodyCount"] for q in cohorts.values()) == 95
assert sum(q["markedBodies"] for q in cohorts.values()) == 93
assert sum(q["unmarkedBodies"] for q in cohorts.values()) == 2
assert cohorts["exp160"]["nativeFaces"] == 575
assert v["tally"]["meshless"]["recheckedNoFaces"] == 19
assert len(v["sharedGhostByteStreams"]) == 1
print(json.dumps({
    "cohorts": cohorts, "controlScore": v["tally"], "nativeSelectionSha": v["nativeSelectionSha"],
    "sharedGhostByteStreams": v["sharedGhostByteStreams"], "native": native, "comparison": v["rows"],
}, indent=2))
