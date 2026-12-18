"""EXP-958. Save complete ring checks in two compressed reports."""
import json
import lzma
from pathlib import Path
import sys

src=json.loads(Path(sys.argv[1]).read_text())
dest=Path(sys.argv[2])
for k,name in [(1,'apex-fans'),(2,'two-ring-grids')]:
    report=dict(counts=src['counts'],cases=[r for r in src['cases'] if r['boundaryRings']==k])
    payload=json.dumps(report,separators=(',',':')).encode()
    (dest/(name+'.json.xz')).write_bytes(lzma.compress(payload,preset=9))
