"""EXP-398. Locate flagged sketch-pattern rows and split the old pair header."""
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

    def add(d, i, custom, label, a, z, allowed=('outside',)):
        assert a <= z
        if a != z:
            out[d[:8], i, None].append((a, z, custom + '.' + label, 397, allowed))

    for d, i, code, a, z, rows in checked(397):
        prefix = 'sketchPattern'
        add(d, i, prefix, 'count', a, a + 2)
        for p, q, end, flag, handles, tail in rows:
            assert len(handles) == 2 and q == end + 60
            add(d, i, prefix, 'prefixUnknown', p, p + 8)
            add(d, i, prefix, 'minusOne', p + 8, p + 12)
            add(d, i, prefix, 'prefixFieldsUnknown', p + 12, p + 28)
            add(d, i, prefix, 'constraintType', p + 28, p + 32)
            add(d, i, prefix, 'pairForm', p + 32, p + 34)
            add(d, i, prefix, 'linkFlag', p + 34, p + 36)
            add(d, i, prefix, 'zero', p + 36, p + 38)
            add(d, i, prefix, 'wordsUnknown', p + 38, p + 42)
            for j, ((x, y, mode, v), index) in enumerate(handles):
                key = ('firstHandle', 'secondHandle')[j]
                add(d, i, prefix, key + ('Declaration' if mode == 'declaration' else 'Class'), x, y)
                add(d, i, prefix, key + 'Index', y, y + 2)
                add(d, i, prefix, key + 'MinusOneAndZero', y + 2, y + 10)
            add(d, i, prefix, 'bodyFieldsUnknown', end, end + 8)
            add(d, i, prefix, 'twoMinusOneWords', end + 8, end + 16)
            add(d, i, prefix, 'beforeLinksUnknown', end + 16, end + 42)
            label = ('predecessorIndex', 'successorIndex') if not flag else ('earlierLinkIndex', 'otherLinkIndex')
            add(d, i, prefix, label[0], end + 42, end + 44)
            add(d, i, prefix, label[1], end + 44, end + 46)
            add(d, i, prefix, 'rowIndex', end + 46, end + 48)
            add(d, i, prefix, 'instanceFieldsUnknown', end + 48, q)
    for d, i, code, a, z, cycles, _, _, _, rr in checked(395):
        for p in range(a + 2, z, 126):
            old = ('sketchPattern.arityAndZero',)
            add(d, i, 'sketchPattern', 'pairForm', p + 32, p + 34, old)
            add(d, i, 'sketchPattern', 'linkFlag', p + 34, p + 36, old)
            add(d, i, 'sketchPattern', 'zero', p + 36, p + 38, old)
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387, 391, 396)]
    remaining = json.loads((BASE / 'EXP396/counts.json').read_text())['remainingBytes']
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
