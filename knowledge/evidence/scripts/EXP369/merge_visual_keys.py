"""EXP-369. Locate visual-state keys and dimension captions in the atlas."""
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

    def add(d, i, j, a, z, family, name, source, allowed=('outside',)):
        assert a <= z
        if a != z:
            out[d[:8], i, j].append((a, z, family + '.' + name, source, allowed))

    for d, i, j, c, start, p, a, z, q, u, names in checked(368):
        def vis(x, y, name):
            add(d, i, j, x, y, 'visualKeys', name, 368)
        assert start == 8 and (z - a) % 12 == 0
        vis(0, 4, 'saveCode')
        vis(4, 8, 'streamWordUnknown')
        vis(start, p, 'classDeclaration')
        vis(p, a - 4, 'headerWordsUnknown')
        vis(a - 4, a, 'keyCount')
        for x in range(a, z, 12):
            vis(x, x + 4, 'orderedKeyUnknown')
            vis(x + 4, x + 8, 'nameId')
            vis(x + 8, x + 12, 'one')
        vis(z, z + 4, 'nameCount')
        cur = z + 4
        for x, y, end in names:
            assert cur == x
            vis(x, x + 4, 'nameId')
            vis(x + 4, y, 'nameCString')
            vis(y, y + 4, 'ownerCandidateUnknown')
            vis(y + 4, y + 8, 'zero')
            if end - y == 12:
                vis(y + 8, end, 'nameFlagUnknown')
            cur = end
        assert cur == q
        vis(q, u - 4, 'zero')
        vis(u - 4, u, 'nextWordUnknown')

    for d, i, _, start, p, q, a, x, end, _, _ in checked(367):
        def cap(y, z, name):
            add(d, i, None, y, z, 'dimensionCaption', name, 367)
        cap(start, p, 'classDeclaration')
        cap(p, q, 'captionCString')
        cap(q, q + 16, 'twoF64Unknown')
        cap(q + 16, q + 24, 'zeroF64')
        cap(q + 24, a, 'one')
        cap(a, x, 'fontClassTag')
        cap(x, end, 'fontCString')
        cap(end, end + 8, 'firstF64Unknown')

    for d, i, _, rows, _ in checked(366):
        for p, q, z in rows:
            add(d, i, None, p, q, 'managerConversion', 'thirdRowOne', 366,
                ('managerConversion.thirdRowPairUnknown',))
            add(d, i, None, q, z, 'managerConversion', 'thirdRowCategory', 366,
                ('managerConversion.thirdRowPairUnknown',))
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365)]
    remaining = json.loads((BASE / 'EXP365/counts.json').read_text())['remainingBytes']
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
