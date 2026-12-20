"""Check included legacy CMgrHdr bytes against the current atlas."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import coverage as atlas

proof = json.loads(Path(sys.argv[2]).read_text())
by_hash = {r['h']: r for r in proof['legacy']}
selected = {}
for h, (_, _, _, _, streams) in atlas.read(186, 'atlas').items():
    if h not in by_hash:
        continue
    windows = [(i, n) for i, (kind, n, _) in enumerate(streams) if kind == 'CMgrHdr']
    assert len(windows) == 1
    i, n = windows[0]
    assert n == by_hash[h]['headerBytes']
    selected[(h[:8], i)] = (by_hash[h], n)
assert len(selected) == len(by_hash)
ledger = {(h, i): rs for h, i, rs in atlas.read(186, 'ledger') if (h, i) in selected}
for e in atlas.ATLAS_DELTAS:
    for h, i, j, rs in atlas.checked(e, 'delta'):
        if j is None and (h, i) in selected:
            ledger[h, i] = atlas.merge(ledger[h, i], rs, selected[h, i][1])
rows = []
for (h, i), (r, n) in sorted(selected.items()):
    assert ledger[h, i] == [[0, n, 'outside']]
    z = r['stringEnd']
    rows.append([h, i, None, [
        [0, 25, 'legacyConfigHeader.managerClass'],
        [25, 27, 'legacyConfigHeader.rowCount'],
        [27, 49, 'legacyConfigHeader.rowClass'],
        [49, 53, 'legacyConfigHeader.leadingWordUnknown'],
        [53, z, 'legacyConfigHeader.configurationName'],
        [z, z + 4, 'legacyConfigHeader.configurationId'],
        [z + 4, n, 'legacyConfigHeader.postIdWordUnknown'],
    ]])
print(json.dumps(rows, separators=(',', ':')))
