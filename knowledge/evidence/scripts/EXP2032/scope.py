import json,lzma,sys
from collections import Counter
from pathlib import Path
s=Path(sys.argv[1])
p=json.load(lzma.open(s/'EXP1587/proof.json.xz'))
i=json.loads((s/'EXP2026/inventory.json').read_bytes())
have={x['fileSHA256'] for k in ('solids','additionalSourceCases','sheets') for x in i[k]}
out=[r for r in p if r['h'] not in have]
assert len(out)==57 and all(r['status']=='exact planar line-loop refused' for r in out)
assert len({r['h'] for r in p})==89
print(json.dumps(out))
