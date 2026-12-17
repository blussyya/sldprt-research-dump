"""EXP-459. Locate renamed parameter nodes and checked scalar values."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 339)]
from extend import checked, merge, plan, read, write
from version_coverage import DELTAS


def annotations():
    out=defaultdict(list)
    for d,i,code,p,q,off,kind,comparison,width,key in checked(458):
        def add(x,y,name):
            if x<y:
                out[d[:8],i,None].append((x,y,'namedScalar.'+name,458,('outside','sketchDimension.parameterPrefixUnknown')))
        add(p,q,'nameNode')
        add(q,q+7,'headerZeros')
        add(q+7,q+8,'flagUnknown')
        add(q+8,q+12,'signedSentinel')
        add(q+12,off,'headerTailUnknown')
        if width:
            add(off,off+width,'scalarF64' if width==8 else 'scalarU32')
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387, 391, 396, 398, 401, 410, 418, 425, 431, 445)]
    remaining = json.loads((BASE / 'EXP445/counts.json').read_text())['remainingBytes']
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
