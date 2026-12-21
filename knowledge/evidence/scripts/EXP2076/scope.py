"""Read the two clock proof inputs without copying their source payloads."""
import json
import lzma
from pathlib import Path
import sys

scripts,windows=map(Path,sys.argv[1:])
out={'original':json.loads(windows.read_text())}
for k in ('original','net'):
    with lzma.open(scripts/'EXP1240'/f'{k}-clock-prefix.json.xz','rt') as f:
        proof=json.load(f)
    out[k+'Clocks']=[x for x in proof['rows'] if x['stampMatches'] and x['detailMatches']]
print(json.dumps(out,separators=(',',':')))
