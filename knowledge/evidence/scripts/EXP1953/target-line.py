from pathlib import Path
import json
import lzma
import sys
s=Path(sys.argv[1])
old=json.loads(lzma.decompress(b"".join(q.read_bytes() for q in sorted((s/"EXP1589").glob("proof.part??.xz")))))
p,=json.load(sys.stdin)
assert p["h"].startswith("0fae4a96") and p["config"]==3 and p["code"]==10000
c=p.pop("cellCounts");w=p.pop("cellWitness");d=p.pop("cellDigest")
b,=(r for r in old if r["h"]==p["h"])
assert b==p and p["solidBodies"]==1
assert p["endpoints"]=={"exact":11,"off":1}
assert c["literal mismatch excludes"]==c["two endpoint equation excludes"]==1
assert c["referenced POINT back-link agrees"]==12 and w["single"]==[61,49,2]
keys=("h","config","code","solidBodies","endpoints")
print(json.dumps({**{k:p[k] for k in keys},"roundingCounts":c,"witnesses":w,"scopeDigest":d},sort_keys=True,separators=(",",":")))
