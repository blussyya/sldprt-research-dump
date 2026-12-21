import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1]); I=json.loads((p/'EXP2026/inventory.json').read_text())
excluded={r['fileSHA256']for k in ('solids','sheets','additionalSourceCases') for r in I[k]}
q=[r for r in json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows'] if r['h'][:8] in ('3ec02e9b','3f7e6dc3')]
assert len(q)==2 and all(r['h'] not in excluded for r in q)
print(json.dumps([{'membership':r} for r in q]))
