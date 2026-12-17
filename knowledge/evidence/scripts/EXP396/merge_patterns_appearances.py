"""EXP-396. Locate old appearance and sketch-pattern records."""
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

    def add(d, i, j, exp, prefix, spans):
        for a, z, label in spans:
            assert a <= z
            if a != z:
                out[d[:8], i, j].append((a, z, prefix + '.' + label, exp, ('outside',)))

    for d, i, j, c, a, p, first, second, q, offsets, lead, tail, _ in checked(394):
        spans = [(a, a + 4, 'initialRGB'), (a + 4, p, 'prefixWordsUnknown'),
                 (p, first, 'firstCString'), (first, second, 'secondCString'),
                 (second, q, 'fourScalarFieldsUnknown')]
        if offsets is not None:
            b, be, n, ne, t, te, detail, de, pair, at, end = offsets
            spans += [(q, q + 16, 'prefixUnknown'), (q + 16, q + 20, 'mode')]
            if lead:
                x, z = lead
                spans += [(q + 20, q + 36, 'repeatedDoublesUnknown'),
                          (q + 36, x, 'extendedPrefixUnknown'), (x, z, 'auxiliaryCString'),
                          (z, b, 'extendedSuffixUnknown')]
            else:
                spans.append((q + 20, b, 'compactPrefixUnknown'))
            spans += [(b, be, 'propertyCString'), (be, n, 'appearancePrefixUnknown'),
                      (n, ne, 'appearanceName'), (ne, ne + 1, 'appearanceFlag'),
                      (ne + 1, ne + 5, 'packedRGB'), (ne + 5, t, 'texturePrefixUnknown'),
                      (t, te, 'textureCString'), (te, detail, 'detailPrefixUnknown'),
                      (detail, de, 'detailCString'), (de, pair - 8, 'detailNumbersUnknown'),
                      (pair - 8, pair, 'f32NinetyAndOne'), (pair, at, 'repeatedF32Unknown'),
                      (at, end, 'tailCString')]
            if tail:
                (x, xend), (y, yend) = tail
                spans += [(end, x, 'tailPrefixUnknown'), (x, xend, 'emptyCString'),
                          (xend, y, 'tailMiddleUnknown'), (y, yend, 'emptyCString'),
                          (yend, end + 32, 'tailSuffixUnknown'),
                          (end + 32, end + 36, 'tailMinusOne')]
        add(d, i, j, 394, 'legacyAppearance', spans)

    for d, i, code, a, z, cycles, _, _, _, rr in checked(395):
        assert a + 2 + 126 * len(rr) == z and sum(cycles) == len(rr)
        add(d, i, None, 395, 'sketchPattern', [(a, a + 2, 'count')])
        for p in range(a + 2, z, 126):
            fields = [
                (0, 8, 'prefixUnknown'), (8, 12, 'minusOne'), (12, 28, 'prefixFieldsUnknown'),
                (28, 32, 'constraintType'), (32, 38, 'arityAndZero'), (38, 42, 'wordsUnknown'),
                (42, 44, 'firstHandleClass'), (44, 46, 'firstHandleIndex'),
                (46, 54, 'firstHandleMinusOneAndZero'),
                (54, 56, 'secondHandleClass'), (56, 58, 'secondHandleIndex'),
                (58, 66, 'secondHandleMinusOneAndZero'), (66, 74, 'bodyFieldsUnknown'),
                (74, 82, 'twoMinusOneWords'), (82, 108, 'beforeLinksUnknown'),
                (108, 110, 'predecessorIndex'), (110, 112, 'successorIndex'),
                (112, 114, 'rowIndex'), (114, 126, 'instanceFieldsUnknown'),
            ]
            add(d, i, None, 395, 'sketchPattern', [(p + x, p + y, k) for x, y, k in fields])
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387, 391)]
    remaining = json.loads((BASE / 'EXP391/counts.json').read_text())['remainingBytes']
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
