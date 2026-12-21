from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

from control import feasible

p = Path(sys.argv[1])
base = json.loads(lzma.decompress(b"".join(q.read_bytes() for q in sorted((p/"EXP1589").glob("proof.part??.xz")))))
line = json.loads((p/"EXP1943/proof.json").read_bytes())
cur, controls = json.load(sys.stdin)
assert len(cur) == len(base) == 1214
keep = {"both endpoints literally exact", "cell exclusion even with variable direction",
        "fixed direction: strict witness", "fixed direction: zero-component cells disjoint",
        "fixed direction: parameter interval empty", "fixed direction: shared origin infeasible"}

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()

by = defaultdict(Counter)
blind = defaultdict(Counter)
scopes = {}
oldCases = []
witnesses = {}
results = {}
for a,b in zip(cur,base,strict=True):
    d = a.pop("cellDigest")
    c = a.pop("cellCounts")
    w = a.pop("cellWitness")
    assert a == b
    assert len(d) == 64 and c.get("literal exact control",0) == a["endpoints"]["exact"]
    assert c.get("literal mismatch excludes",0)+c.get("literal mismatch overlaps",0) == a["endpoints"]["off"]
    n = a["endpoints"]["exact"]+a["endpoints"]["off"]
    q = {k:v for k,v in c.items() if k in keep}
    assert sum(q.values())*2 == n
    assert c.get("referenced POINT back-link agrees",0)==n
    g,h = a["group"],a["h"]
    assert h not in scopes
    scopes[h] = g
    results[h] = set(q)
    o = {k:v for k,v in w.items() if k not in keep}
    if o:
        assert set(o) <= {"single","pair","pairOnly"}
        oldCases.append([h,g,a["config"],a["code"],d,o,{k:v for k,v in c.items() if k not in keep}])
    by[g].update(q)
    for k,v in w.items():
        if k in keep:
            witnesses.setdefault(g+":"+k,[h,a["config"],a["code"],v])
assert sha256(canonical(oldCases)).hexdigest()==line["sourceCaseDigest"]

for h,k,a,b,o,d in controls:
    assert k in results[h]
    results[h].remove(k)
    assert feasible(a,b,o,d)==(k in {"both endpoints literally exact","fixed direction: strict witness"})
    blind[scopes[h]][k]+=1
assert not any(results.values())
print(canonical(dict(counts=by,independentChecks=blind,witnesses=witnesses,reproducedLineSHA256=line["sourceCaseDigest"])).decode())
