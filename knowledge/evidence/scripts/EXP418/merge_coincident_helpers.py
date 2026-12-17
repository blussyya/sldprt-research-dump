"""EXP-418. Locate the counted coincident helper relations."""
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
    for d, i, code, a, p, stop, z, records, third, special in checked(416):
        def add(x, y, name):
            assert x <= y
            if x != y:
                out[d[:8], i, None].append((x, y, 'relationHelpers.' + name, 416, ('outside',)))
        assert p == a + 2
        add(a, p, 'pairCount')
        variants = {x: helper for x, _, _, _, helper in special if helper is not None}
        for start, end, kind, off, handles in records:
            assert start == p
            add(start, start + 8, 'prefixUnknown')
            add(start + 8, start + 12, 'minusOne')
            add(start + 12, start + off, 'afterSentinelUnknown')
            add(start + off, start + off + 4, 'relationType')
            q = start + off + (16 if off == 26 else 14)
            add(start + off + 4, q, 'formFieldsUnknown')
            for tag, idx, cls in handles:
                r = q + (len(cls) + 6 if cls else 2)
                add(q, r, 'handleDeclaration' if cls else 'handleTag')
                add(r, r + 2, 'handleSlot')
                q = r + (10 if code >= 7000 else 6)
                add(r + 2, q, 'handleTrailer')
            if start in variants:
                at, obj, body, tail, items, name, t = variants[start]
                assert q == at
                add(at, obj, 'helperPrefix')
                add(obj, body, 'helperArrayTag')
                add(body, body + 2, 'helperArrayCount')
                for x, y, r, tag, v, name in items:
                    add(x, y, 'helperItemTag')
                    if tag:
                        assert r - y == 18
                        add(y, r - 2, 'helperTwoValuesUnknown')
                        add(r - 2, r, 'helperItemTrailer')
                add(tail, tail + 2, 'helperMarker')
                add(tail + 2, tail + 10, 'twoMinusOnes')
                add(tail + 10, end, 'afterHelperUnknown')
            else:
                assert q + 40 == end
                add(q, q + 8, 'ordinaryPrefixUnknown')
                add(q + 8, q + 16, 'twoMinusOnes')
                add(q + 16, end, 'ordinaryTrailerUnknown')
            p = end
        assert p == stop and not third and z == stop + 2
        add(stop, z, 'threeEntityCountZero')
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387, 391, 396, 398, 401, 410)]
    remaining = json.loads((BASE / 'EXP410/counts.json').read_text())['remainingBytes']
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
