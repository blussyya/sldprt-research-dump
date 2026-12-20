"""Apply subsequent static expanded atlas deltas to the EXP1670 frame baseline."""
from bisect import bisect_right
import hashlib
import json
import lzma
from pathlib import Path
import sys

scope = json.loads(Path(sys.argv[1]).read_text())
root = Path(sys.argv[2])
mode = sys.argv[3] if len(sys.argv) == 4 else 'audit'
assert mode in ('audit', 'scope')
keys = {(r['h'][:8], r['stream'], r['frame']): r for r in scope}
assert len(keys) == 289
applied = (1669, 1671, 1674, 1675, 1676)
assert set(applied) == {n for n in range(1668, 1681) if (root / f'EXP{n}' / 'delta.json.xz').is_file()}
replay = []
for n in applied:
    p = root / f'EXP{n}'
    raw = lzma.decompress((p / 'delta.json.xz').read_bytes())
    actual = hashlib.sha256(raw).hexdigest()
    assert json.loads((p / 'counts.json').read_text())['deltaSHA256'] == actual
    edits = json.loads(raw)
    matching = spans = width = 0
    for k, i, j, patch in edits:
        row = keys.get((k, i, j))
        if row is None:
            continue
        matching += 1
        old = row['labels']
        merged = []
        at = previous_index = 0
        for a, z, label, exp, previous in patch:
            assert at <= a < z <= row['bytes'] and exp == n
            pick = bisect_right(old, a, key=lambda r: r[0]) - 1
            p0, q0, old_label, *tail = old[pick]
            assert p0 <= a < z <= q0 and old_label == previous and pick >= previous_index
            if previous_index < pick:
                current = old[previous_index]
                if at < current[1]:
                    merged.append([max(at, current[0]), *current[1:]])
                merged.extend(old[previous_index + 1:pick])
            if max(at, p0) < a:
                merged.append([max(at, p0), a, old_label, *tail])
            merged.append([a, z, label])
            previous_index = pick
            at = z
            spans += 1
            width += z-a
        current = old[previous_index]
        if at < current[1]:
            merged.append([max(at, current[0]), *current[1:]])
        merged.extend(old[previous_index+1:])
        tip = 0
        for a, z, *_ in merged:
            assert a == tip < z
            tip = z
        assert tip == row['bytes']
        row['labels'] = merged
    replay.append([n, actual, len(edits), matching, spans, width])
assert [(n, frames, spans, width) for n, _, _, frames, spans, width in replay if frames] == [(1675, 5, 495, 3960)]
print(json.dumps(scope if mode == 'scope' else replay, sort_keys=True, separators=(',', ':')))
