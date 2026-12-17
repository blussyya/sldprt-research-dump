"""EXP-401. Locate spatial point lists and the reference dimension frames."""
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

    def add(d, i, exp, prefix, a, z, label, allowed=('outside',)):
        assert a <= z
        if a != z:
            out[d[:8], i, None].append((a, z, prefix + '.' + label, exp, allowed))

    for d, i, code, a, z, rows in checked(399):
        assert rows[0][0] + 10 == a and rows[-1][1] == z
        for x, y, label in ((a, a + 2, 'classTag'), (a + 2, a + 6, 'count')):
            add(d, i, 399, 'spatialPointList', x, y, label)
        for j, (p, end, ident, flag, word, slots, tail, is_zero) in enumerate(rows):
            if j:
                assert p == rows[j - 1][1]
            fields = [
                (p + (16 if not j else 0), p + 18, 'prefixUnknown'),
                (p + 18, p + 22, 'wordUnknown'), (p + 22, p + 26, 'pointNumber'),
                (p + 26, p + 31, 'preMarkerUnknown'),
                (p + 31, p + 43, 'pointMarker'), (p + 43, p + 74, 'attributeWordsUnknown'),
                (p + 74, p + 82, 'one'), (p + 82, p + 84, 'pointType'),
                (p + 84, p + 108, 'xyz'), (p + 108, p + 110, 'flagsUnknown'),
                (p + 110, p + 112, 'wordBeforeHandlesUnknown'),
                (tail, tail + 2, 'wordAfterHandlesUnknown'), (tail + 2, tail + 6, 'minusTwo'),
                (tail + 6, end, 'trailerUnknown'),
            ]
            for x, y, slot in slots:
                fields.append((x, x + 2, 'nullTag' if slot is None else 'handleClass'))
                if slot is not None:
                    fields.extend(((x + 2, x + 4, 'handleSlot'), (x + 4, y, 'handleMinusOneAndZero')))
            for x, y, label in fields:
                add(d, i, 399, 'spatialPoint', x, y, label)

    for d, i, a, m, hits, controls in checked(400):
        assert m - a == 1337
        for x, z, label in ((15, 87, 'basis'), (87, 111, 'localShift'),
                            (493, 517, 'firstLocalPosition'), (541, 565, 'secondLocalPosition')):
            prior = ('outside', 'referenceDisplay.beforeFavouriteUnknown') if x >= 493 else ('outside',)
            add(d, i, 400, 'referenceDimensionPlacement', a + x, a + z, label, prior)
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387, 391, 396, 398)]
    remaining = json.loads((BASE / 'EXP398/counts.json').read_text())['remainingBytes']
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
