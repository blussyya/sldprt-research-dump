"""EXP-445. Locate the planar text arrays in the extracted archive."""
import json
import gzip
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 339)]
from extend import checked, merge, plan, read, write
from version_coverage import DELTAS


def annotations():
    p=BASE/'EXP444'
    body=gzip.decompress((p/'original-ranges.json.gz').read_bytes())
    stats=json.loads((p/'original-counts.json').read_text())
    assert hashlib.sha256(body).hexdigest()==stats['rangesSHA256']
    out=defaultdict(list)
    for d,i,code,m,r in json.loads(body):
        def add(x,y,name):
            assert x<y
            out[d[:8],i,None].append((x,y,'textContour.'+name,444,('outside',)))
        a=r['start']
        add(a,r['counts'],'count')
        add(r['counts'],r['types'],'curvesPerContour')
        add(r['types'],r['perPiece'],'curveKind')
        add(r['perPiece'],r['first'],'pointsPerCurve')
        add(r['first'],r['geometryEnd'],'planarTriples')
        add(r['geometryEnd'],r['geometryEnd']+8,'placementFlagsUnknown')
        add(r['geometryEnd']+8,r['anchors'],'placementCount')
        add(r['anchors'],r['distribution'],'placementTriples')
        add(r['distribution'],r['directions'],'contoursPerPlacement')
        add(r['directions'],r['end'],'placementUnitDirections')
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375, 378, 383, 385, 387, 391, 396, 398, 401, 410, 418, 425, 431)]
    remaining = json.loads((BASE / 'EXP431/counts.json').read_text())['remainingBytes']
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
