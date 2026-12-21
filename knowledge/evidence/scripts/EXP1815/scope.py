from collections import Counter
from pathlib import Path
import json,lzma,sys
s,t=map(Path,sys.argv[1:])
prior=json.loads((s/'EXP1802/proof.json').read_text())
target={r['file'] for r in prior['rows']}
assert len(target)==2
roster=json.loads(lzma.decompress((s/'EXP1448/checked.json.xz').read_bytes()))
roster['rows']=[r for r in roster['rows'] if r['h'] in target]
assert {r['h'] for r in roster['rows']}==target and len(roster['rows'])==2
(t/'roster').write_text(json.dumps(roster))
rows=json.loads(lzma.decompress((s/'EXP1795/proof-v.json.xz').read_bytes()))
rows=[r for r in rows if r['h'] in target]
assert {r['h'] for r in rows}==target and len(rows)==2
(t/'fin-proof.json.xz').write_bytes(lzma.compress(json.dumps(rows).encode()))
counts=Counter(complete=len(rows))
for r in rows:counts.update(r['counts'])
(t/'expected-census.json').write_text(json.dumps(counts))
