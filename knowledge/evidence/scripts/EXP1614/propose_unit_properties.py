"""Refine only corroborated low bytes inside the unit table's common body."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import coverage as atlas

p = json.loads(Path(sys.argv[2]).read_text())
files = atlas.read(186, 'atlas')
wanted = {}
for h, _, cfg, i, fields in p['rows']:
    kind, n, _ = files[h][4][i]
    assert kind == 'Config-N'
    assert all(got == xml and word for _, _, xml, got, _, word in fields)
    assert (h[:8], i) not in wanted
    wanted[h[:8], i] = (n, fields)
ledger = {(d, i): rs for d, i, rs in atlas.read(186, 'ledger') if (d, i) in wanted}
for e in atlas.ATLAS_DELTAS:
    for d, i, j, rs in atlas.checked(e, 'delta'):
        if j is None and (d, i) in ledger:
            ledger[d, i] = atlas.merge(ledger[d, i], rs, wanted[d, i][0])
rows = []
for (d, i), (_, fields) in sorted(wanted.items()):
    spans = sorted([pos, pos+1, 'unitTable.'+label+'LowByte'] for label, pos, *_ in fields)
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
    delta = []
    for a, z, label in spans:
        old = 'unitTable.archiveWord' if label.endswith('DecimalPlacesLowByte') else 'unitTable.commonBodyUnknown'
        assert [k for p, q, k, *_ in ledger[d, i] if p<=a<z<=q]==[old], (d, i, a, old)
        delta.append([a,z,label,1614,old])
    atlas.merge(ledger[d, i], delta, wanted[d, i][0])
    rows.append([d, i, None, delta])
print(json.dumps(rows, separators=(',', ':')), end='')
