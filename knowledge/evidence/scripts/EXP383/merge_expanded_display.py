"""EXP-383. Locate the long display-array form and name the texture axes."""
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
    proved = {(d, i, j, z) for d, i, j, _, z, _ in checked(382)}
    for d, i, j, code, z, vertices, (p, u, q, r, end, n, m, k, opt) in checked(381):
        def add(a, b, name, source=381, allowed=('outside',)):
            assert a <= b <= end
            if a != b:
                out[d[:8], i, j].append((a, b, 'expandedDisplay.' + name, source, allowed))
        if p == z + 140:
            for anchor in (p, u + 4, q, *(v for v, _ in opt)):
                add(anchor, anchor + 16, 'arrayHeader')
            add(p + 16, u, 'pairsUnknown')
            add(u, u + 4, 'arrayFlag')
            add(u + 20, q, 'firstTriplesUnknown')
            add(q + 16, r, 'secondTriplesUnknown')
            add(r, r + 4, 'scalarFlag')
            for ix, (start, stop) in enumerate(opt):
                add(start + 16, stop, ('first' if ix == 0 else 'second') + 'ScalarsUnknown')
        if (d, i, j, z) in proved:
            assert p == z + 132 and n == m == k == vertices
            proved.remove((d, i, j, z))
            add(p + 16, u, 'textureUV', 382, ('expandedDisplay.pairsUnknown',))
            add(u + 20, q, 'textureUAxis', 382, ('expandedDisplay.firstTriplesUnknown',))
            add(q + 16, r, 'textureVAxis', 382, ('expandedDisplay.secondTriplesUnknown',))
    assert not proved
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378)]
    remaining = json.loads((BASE / 'EXP378/counts.json').read_text())['remainingBytes']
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
