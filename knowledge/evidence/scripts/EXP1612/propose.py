"""Locate the independently typed count-eight scalar within current atlas gaps."""
import json
from pathlib import Path
import sys

scope, original = [json.loads(Path(p).read_text()) for p in sys.argv[1:]]
rows = [row for group in scope for row in group["rows"]]
out = []
for q in original:
    if q["count"] != 8 or len(q["typedExact"]) != 1:
        continue
    if not q["typedExact"][0][2] or not q["priorGeometryWitness"]:
        continue
    assert q["matched"] and all(r["sharedStamp"] for r in q["matched"])
    assert len(q["matched"]) == 8
    assert len({(r["section"],r["state"]) for r in q["matched"]}) == 1
    assert not any(q["controls"].values())
    start = q["at"]
    gap, = [r for r in rows if r[:3] == [q["file"], q["stream"], q["code"]]
            and r[3] <= start < start+8 <= r[4]]
    out.append([*gap[:3], start, start+8, "sketchLoopOffset.storedSignedOffsetMetresF64"])
assert len(out) == 4
print(json.dumps({"newBytes": 32, "ranges": out}, sort_keys=True, separators=(",",":")))
