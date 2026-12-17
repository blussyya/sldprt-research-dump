"""EXP-425. Locate the counted lists containing extended planar points."""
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

    def add(d, i, a, z, label):
        assert a <= z
        if a != z:
            out[d[:8], i, None].append((a, z, 'extendedSketch.' + label, 424, ('outside',)))

    for d, i, code, a, z, np, nl, na, rows in checked(424):
        assert np and len(rows) == np + nl + na
        add(d, i, a, a + 2, 'pointCount')
        add(d, i, a + 2, a + 4, 'pointCountHighZero')
        ends = [r[3] for r in rows[:np]]
        p = ends[-1]
        add(d, i, p, p + 2, 'lineCount')
        add(d, i, p + 2, p + 6, 'lineCountTailUnknown')
        if nl:
            p = rows[np + nl - 1][3]
        else:
            p += 6
        add(d, i, p, p + 6, 'lineArcBridgeZeros')
        add(d, i, p + 6, p + 8, 'arcCount')
        add(d, i, p + 8, p + 12, 'arcCountTailUnknown')
        assert z == (rows[-1][3] + 20 if na else p + 12)
        for kind, token, start, end, data, tail, handles, marked, ext in rows:
            point = kind == 'point'
            tag = start + (45 if point else 43)
            marker = start + (19 if point else 17)
            add(d, i, start, marker, kind + 'AttributesUnknown')
            add(d, i, marker, marker + 4, 'alternateMarker' if marked else 'markerMinusOne')
            add(d, i, marker + 4, tag, kind + 'AttributesMiddleUnknown')
            if ext is not None:
                x, y, suffix, tags = ext
                assert (x,y) == (tag,tail)
                for p, q, mode, name in tags:
                    assert p == x
                    add(d, i, p, q, 'externalTag')
                    x = q
                add(d, i, x, suffix, 'externalFieldsUnknown')
                add(d, i, suffix, tail, 'externalNameCString')
            else:
                add(d, i, tag, tail, 'externalObjectUnknown' if tail-tag>2 else 'nullObjectTag')
            add(d, i, tail, data, kind + 'AttributeTailUnknown')
            if point:
                add(d, i, data, data + 2, 'pointType')
                add(d, i, data + 2, data + 18, 'pointXY')
                if token == 'x':
                    assert end == data + 68
                    add(d, i, data + 18, data + 28, 'extendedPointMarker')
                    add(d, i, data + 28, data + 32, 'extendedPointFlagsUnknown')
                    add(d, i, data + 32, data + 64, 'extendedPointTwoXY')
                    add(d, i, data + 64, end, 'extendedPointTrailer')
                else:
                    add(d, i, data + 18, end, 'pointSlotsAndFieldsUnknown')
            else:
                add(d, i, data, data + 4, kind + 'EndpointSlots')
                add(d, i, data + 4, end, kind + 'FieldsUnknown')
                if kind == 'arc':
                    add(d, i, end, end + 2, 'arcCentreSlot')
                    add(d, i, end + 2, end + 18, 'arcFourMinusTwo')
                    add(d, i, end + 18, end + 20, 'arcTailUnknown')
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387, 391, 396, 398, 401, 410, 418)]
    remaining = json.loads((BASE / 'EXP418/counts.json').read_text())['remainingBytes']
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
