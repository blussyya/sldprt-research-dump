from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

def canonical(value):
    return json.dumps(value,separators=(",",":"),sort_keys=True).encode()

def index(rows):
    out = {}
    for r in rows:
        k = tuple(r[x] for x in ("h","group","config","code"))
        assert k not in out
        out[k] = r
    return out

def compressed(p):
    with lzma.open(p, "rt") as f:
        return json.load(f)

def mask(b):
    return "".join(k for k,v in zip("LCP",b,strict=True) if v) or "-"

p = Path(sys.argv[1])
line_rows = json.load(sys.stdin)
line_ref = json.loads((p/"EXP1943/proof.json").read_bytes())
baseline = json.loads(lzma.decompress(b"".join(q.read_bytes() for q in sorted((p/"EXP1589").glob("proof.part??.xz")))))
circle_rows = compressed(p/"EXP1944/scopes.json.xz")
plane_rows = compressed(p/"EXP1945/merged.json.xz")["perSource"]
scope, line, circle, plane = map(index, (baseline,line_rows,circle_rows,plane_rows))
assert len(scope)==1214 and scope.keys()==line.keys()==circle.keys()==plane.keys()
witness_rows = []
groups = defaultdict(Counter)
examples = {}
masks = []
for k,i in scope.items():
    h,g,config,code = k
    row = line[k]
    a,d,w = [row.pop(x) for x in ("cellCounts","cellDigest","cellWitness")]
    assert row==i
    if w:
        witness_rows.append([*k,d,w,a])
    b = circle[k]["counts"]
    c = plane[k]["count"]
    get = lambda r,n: r.get(n,0)
    measured = (i["endpoints"]["exact"]+i["endpoints"]["off"],
                2*b["checkedEdges"],
                sum(get(c,x) for x in ("literal exact control","literal mismatch excludes","literal mismatch overlaps")))
    assert measured[0]==get(a,"referenced POINT back-link agrees")
    assert measured[1]==sum(b[s] for s in ("exactEndpoint","excludedEndpoint","overlapEndpoint"))
    assert measured[2]==get(c,"point owner reciprocal")
    endpoint = (get(a,"literal mismatch excludes"),b["excludedEndpoint"],get(c,"literal mismatch excludes"))
    pair = (get(a,"two endpoint exclusion despite both single overlaps"),b["pairOnlyExclusion"],0)
    rejected = tuple(n+q for n,q in zip(endpoint,pair,strict=True))
    assert all(0<=v<=m for v,m in zip(rejected,measured,strict=True))
    assert not any(n and not m for n,m in zip(rejected,measured,strict=True))
    tested,present = mask(measured),mask(rejected)
    groups[g].update({"sources":1,"tested:"+tested:1,"strict:"+present:1,
        "any tested":int(any(measured)),"any strict":int(any(rejected))})
    masks.append([*k,tested,present])
    examples.setdefault(g+":"+present,[h,config,code,tested])
assert sha256(canonical(witness_rows)).hexdigest()==line_ref["sourceCaseDigest"]
assert [groups[g]["any strict"] for g in ("original","net")]==[112,616]
assert [groups[g]["any tested"] for g in ("original","net")]==[178,847]
print(canonical(dict(counts=groups,examples=examples,joinedScopeSHA256=sha256(canonical(masks)).hexdigest(),
                     identicalReferenceScopes=len(scope))).decode())
