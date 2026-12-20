"""Keep the three pinned source locators in the run's temporary directory."""
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
o=json.loads((p/'original.json').read_text())
n=json.loads((p/'net.json').read_text())
ids=set(json.loads((p/'original-ids.json').read_text()))
n=[r for r in n if r['h'] not in ids]
rows=o+n
assert [r['h'][:8] for r in rows]==['636b653d','23c52551','4361a0f3']
for i,row in enumerate(rows):
    (p/f'candidate-{i}.json').write_text(json.dumps(row,separators=(',',':'))+'\n')
