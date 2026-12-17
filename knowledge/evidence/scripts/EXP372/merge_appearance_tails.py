"""EXP-372. Locate root components and appearance tails in the atlas."""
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

    def tail(d, i, j, a, z, rows, source):
        cur = a
        for p, q in rows:
            add(d, i, j, cur, p, 'appearanceTail.fieldsUnknown', source)
            add(d, i, j, p, q, 'appearanceTail.CString', source)
            cur = q
        add(d, i, j, cur, z, 'appearanceTail.fieldsUnknown', source)

    repeated = set()
    for d, i, code, a, z, ss in checked(371):
        repeated.add((d, i, a, z))
        tail(d, i, None, a, z, ss, 371)

    for d, i, j, c, (x, k, a, q, p, z), found in checked(370):
        def root(start, stop, name):
            add(d, i, j, start, stop, 'visualRoot.' + name, 370)
        root(x, k, 'componentClass')
        root(k, a, 'unitComponentClass')
        root(a, a + 35, 'initialZeroBytes')
        if c >= 11000:
            root(a + 35, a + 43, 'prefixUnknown')
            root(a + 43, a + 59, 'fourMinusOneWords')
            root(a + 59, q, 'prefixUnknown')
        else:
            root(a + 35, q, 'prefixUnknown')
        root(q, p, 'visualPropertiesAttributeClass')
        root(p, z, 'one')
        if not found:
            continue
        end, state, state_end, ss = found
        if c == 4400:
            root(end, state, 'nullPropertyTag')
        elif j is not None or (d, i, end, state) not in repeated:
            tail(d, i, j, end, state, ss, 370)
        root(state, state_end, 'visualStateAttributeClass')
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369)]
    remaining = json.loads((BASE / 'EXP369/counts.json').read_text())['remainingBytes']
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
