"""EXP-375. Locate the new face-plane placements and root states."""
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

    def add(d, i, j, a, z, name, source):
        assert a <= z
        if a != z:
            out[d[:8], i, j].append((a, z, name, source, ('outside',)))

    for d, i, c, tag, p, at, end, a, q, flag, constant in checked(373):
        def plane(x, y, name):
            add(d, i, None, x, y, 'defaultNamedPlane.' + name, 373)
        assert at == p + 49 + 72 * flag and end == at + 65 and a == end + 53
        plane(tag, p, 'classTag')
        plane(p, p + 24, 'origin')
        plane(p + 24, p + 48, 'normal')
        plane(p + 48, p + 49, 'rotationFlag')
        plane(p + 49, at, 'rotation')
        plane(at, at + 24, 'translation')
        plane(at + 24, at + 32, 'scaleOne')
        plane(at + 32, at + 33, 'boundsFlagUnknown')
        plane(at + 33, end, 'fourLimits')
        plane(end, a - 8, 'trailerUnknown')
        plane(a - 8, a, 'nameHeadingUnknown')
        plane(a, q, 'nameCString')
        if constant:
            plane(q, q + 44, 'zeroBytes')
            plane(q + 44, q + 60, 'fourMinusOneWords')
            plane(q + 60, q + 68, 'zeroBytes')

    for d, i, j, c, x, a, z, end in checked(374):
        add(d, i, j, x, a, 'visualStateRoot.count', 374)
        for p in range(a, z, 12):
            add(d, i, j, p, p + 4, 'visualStateRoot.nameCandidateUnknown', 374)
            add(d, i, j, p + 4, p + 8, 'visualStateRoot.sixUnknown', 374)
            add(d, i, j, p + 8, p + 12, 'visualStateRoot.oneUnknown', 374)
        add(d, i, j, z, end, 'visualStateRoot.zeroUnknown', 374)
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372)]
    remaining = json.loads((BASE / 'EXP372/counts.json').read_text())['remainingBytes']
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
