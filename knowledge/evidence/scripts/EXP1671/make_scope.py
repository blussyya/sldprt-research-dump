"""Select existing coarse expanded ordinary non-feature native frames without changing the atlas."""
import hashlib
import json
import lzma
from pathlib import Path
import sys

base = Path(sys.argv[1]).resolve()
later = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(base / 'EXP380'))
from lookup_atlas import ATLAS_DELTAS
from extend import read, merge

text = (later / 'coverage.py').read_text()
extra = next(line.split('(*EARLIER, ', 1)[1].rstrip(')') for line in text.splitlines()
             if line.startswith('ATLAS_DELTAS = (*EARLIER, '))
versions = (*ATLAS_DELTAS, *(int(x) for x in extra.split(', ')))
root = later.parent
targets = {}
for h, (code, container, _, _, streams) in read(186, 'atlas').items():
    for i, (kind, size, parts) in enumerate(streams):
        if kind not in ('CnfgObjs', 'Config-N', 'Config-N-Body', 'Default'):
            continue
        for j, (a, z, mode, chunks, n, schema, prior) in enumerate(parts):
            if mode in ('frame', 'implode', 'bare') and any(label == 'plain' for _, _, label, *_ in prior):
                key = (h[:8], i, j)
                assert key not in targets
                targets[key] = dict(h=h, code=code, container=container, stream=i, frame=j, family=kind, mode=mode,
                                    start=a, end=z, streamSize=size, chunks=chunks, bytes=n,
                                    schema=schema, labels=prior)
for exp in versions:
    d = root / f'EXP{exp}'
    if not (d / 'delta.json.xz').exists():
        d = base / f'EXP{exp}'
    data = lzma.decompress((d / 'delta.json.xz').read_bytes())
    want = json.loads((d / 'counts.json').read_text())['deltaSHA256']
    assert hashlib.sha256(data).hexdigest() == want
    for h, i, j, patch in json.loads(data):
        key = h, i, j
        if key in targets:
            row = targets[key]
            row['labels'] = merge(row['labels'], patch, row['bytes'])
rows = [x for _, x in sorted(targets.items()) if any(p[2] == 'plain' for p in x['labels'])]
print(json.dumps(rows, sort_keys=True, separators=(',', ':')))
