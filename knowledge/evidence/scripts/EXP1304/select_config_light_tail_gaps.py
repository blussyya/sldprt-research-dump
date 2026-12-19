"""Select only the code-15000 gaps that still follow checked light headers."""
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

scripts, out = map(Path, sys.argv[1:])
spec = spec_from_file_location('light_gap_atlas', scripts / 'EXP1298' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
files = atlas.read(186, 'atlas')
wanted = {(sha[:8], i): (sha, size)
          for sha, (code, _, _, _, streams) in files.items() if code == 15000
          for i, (kind, size, _) in enumerate(streams) if kind == 'Config-N'}
base = {(h, i): v for h, i, v in atlas.read(186, 'ledger') if (h, i) in wanted}
deltas = [{(h, i): v for h, i, j, v in atlas.checked(n, 'delta')
           if j is None and (h, i) in wanted}
          for n in atlas.ATLAS_DELTAS]
right = {'feature.name', 'view.declaration'}
rows = []
counts = Counter()
for key, (sha, size) in sorted(wanted.items()):
    ledger = base[key]
    for delta in deltas:
        if key in delta:
            ledger = atlas.merge(ledger, delta[key], size)
    for j, (a, z, label, *_) in enumerate(ledger):
        if label != 'outside' or not 0 < j < len(ledger) - 1:
            continue
        if ledger[j - 1][2] != 'lightCopy.prefixWordsUnknown' or ledger[j + 1][2] not in right:
            continue
        next_label = ledger[j + 1][2]
        rows.append([sha, key[1], a, z, next_label])
        counts[next_label] += z - a
result = dict(rows=sorted(rows), outside=counts, originalHashes=sorted(files))
out.write_text(json.dumps(result, sort_keys=True, separators=(',', ':')) + '\n')
