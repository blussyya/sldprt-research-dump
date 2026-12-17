"""EXP-391. Locate the legacy display footer fields and face numbers."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 339)]
from extend import checked, merge, plan, read, write
from version_coverage import DELTAS


def annotations():
    out = defaultdict(list)
    for d, i, j, c, a, p, kind, *_ in checked(390):
        def add(x, z, label):
            assert x <= z
            if x != z:
                out[d[:8], i, j].append((x, z, 'legacyDisplayFooter.' + label, 390, ('outside',)))
        add(a, a + 4, 'zero')
        add(a + 4, a + 8, 'one')
        add(a + 8, a + 12, 'minusOne')
        if kind == 'earlierWord':
            add(a + 12, a + 14, 'selectorUnknown')
            add(p, p + 4, 'referenceWordUnknown')
        elif kind in ('code6000', 'shortTail'):
            assert p == a + 26
            add(a + 12, a + 14, 'selectorUnknown')
            add(a + 14, a + 18, 'referenceWordUnknown')
            add(a + 18, a + 22, 'contextWordUnknown')
            add(a + 22, p, 'zero')
            add(p, p + 4, 'code6000CandidateFaceNumberUnknown' if kind == 'code6000' else 'faceNumber')
        elif kind in ('longTail', 'appearanceThenTail'):
            if kind == 'longTail':
                assert p == a + 34
                add(a + 12, p - 12, 'referenceFieldsUnknown')
            else:
                assert p - 12 > a + 12
            add(p - 12, p - 8, 'one')
            add(p - 8, p - 4, 'minusOne')
            add(p - 4, p, 'two')
            add(p, p + 4, 'faceNumber')
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387)]
    remaining = json.loads((BASE / 'EXP387/counts.json').read_text())['remainingBytes']
    requested = annotations()
    result = []
    added = defaultdict(Counter)
    refined = Counter()
    left = defaultdict(Counter)
    overlap = defaultdict(Counter)

    def join(d, i, j, kind, n, old):
        k = (d[:8], i, j)
        for patch in deltas:
            old = merge(old, patch.pop(k, []), n)
        edit = plan(old, requested.pop(k, []), overlap)
        if edit:
            result.append([*k, edit])
        scale = 'extracted' if j is None else 'expanded'
        for a, z, _, exp, prior in edit:
            if prior == 'outside':
                added[scale][exp] += z - a
            else:
                refined[exp] += z - a
        for a, z, name, *_ in merge(old, edit, n):
            if name == 'outside':
                left[scale][kind] += z - a

    for d, (_, _, _, _, streams) in atlas.items():
        for i, (kind, n, parts) in enumerate(streams):
            join(d, i, None, kind, n, ledger.pop((d[:8], i)))
            for j, p in enumerate(parts):
                join(d, i, j, kind, p[4], p[-1])
    assert not requested and not ledger and not any(deltas)
    current = {k: sum(c.values()) for k, c in left.items()}
    assert all(remaining[k] == current[k] + sum(added[k].values()) for k in remaining)
    result.sort(key=lambda r: (r[0], r[1], -1 if r[2] is None else r[2]))
    print(json.dumps(dict(deltaSHA256=write(out, result), newBytes=added, refinedBytes=refined,
                          overlap=overlap, remaining=left, remainingBytes=current),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
