import json
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent


def load(label):
    data = json.loads((root / f"{label}.json").read_text())
    return {(p["h"], r["edge"]): r for p in data["parts"] for r in p["rows"]}


lo, hi = map(load, ("trim-support", "trim-tight"))
ta, tb = map(load, ("tangent-support", "tangent-tight"))
assert lo.keys() == hi.keys()
assert ta.keys() == tb.keys()
assert {k for k, r in lo.items() if r["orientation"] is None} == ta.keys()
assert len(lo) == 226 and len(ta) == 70
assert all(lo[k]["orientation"] == r["orientation"] for k, r in hi.items())
ordinary = [
    next(w for w in r["W"] if w["sign"] == r["orientation"])
    for r in hi.values() if r["orientation"] is not None
]
assert len(ordinary) == 156 and all(w["witnessOrdered"] for w in ordinary)
assert sum(w["witnessN"] == 2 for w in ordinary) == 4
for k, r in tb.items():
    a, b = r["W"]
    assert ta[k]["expected"] == r["expected"] == a["sign"] == -b["sign"]
    assert r["chosen"] and a["valid"] and a["witnessOrdered"]
    assert a["chartN"] > 2 and not b["witnessOrdered"]
    assert r["eigen"][0] < 0 < r["eigen"][1]
    assert a["terminalMetres"] <= 1e-8 and b["terminalMetres"] <= 1e-8
    assert a["maxInterior"] <= 5e-9 < b["maxInterior"]
    assert a["maxSupport"] <= 1e-13 and b["maxSupport"] <= 1e-13
assert sum(r["reverse"] for r in tb.values()) == 40
assert sum(r["W"][1]["valid"] for r in tb.values()) == 38
assert sum(r["W"][1]["polylineLength"] < r["W"][0]["polylineLength"] for r in tb.values()) == 32
print("226 edges: 156 transverse and 70 mixed LIMIT checks pass.")
