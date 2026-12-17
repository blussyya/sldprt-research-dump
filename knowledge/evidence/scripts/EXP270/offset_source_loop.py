"""EXP-270. Join the offset relation handles to an earlier sketch loop."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 192, 203)]
from arrays import arrays, u16
from feature_nodes import inputs
from virtual import recover

TOL = 1e-9  # metres


def geometry(b, a, k, j):
    points = a[2]
    row = a[k+2][j]
    left, right = struct.unpack_from('<HH', b, row[3])

    def point(i):
        p = points[i][3]+2
        return complex(*struct.unpack_from('<dd', b, p))

    c = u16(b, row[2]) if k == 2 else None
    return k, j, left, right, point(left), point(right), None if c is None else point(c)


def cycles(b, ar, count):
    entities = [geometry(b, ar, k, n) for k in (1, 2) for n in range(len(ar[k+2]))]
    adjacency = defaultdict(list)
    for j, row in enumerate(entities):
        adjacency[row[2]].append(j)
        adjacency[row[3]].append(j)
    done = set()
    for j, row in enumerate(entities):
        if j in done or len(adjacency[row[2]]) != 2:
            continue
        start, index = row[2], j
        p, path, seen = start, [], set()
        while index not in seen:
            k, slot, left, right, a, z, c = entities[index]
            seen.add(index)
            if left == right:
                break
            if p == right:
                left, right, a, z = right, left, z, a
            if left != p or len(adjacency[right]) != 2:
                break
            path.append((k, slot, left, right, a, z, c))
            p = right
            index, = (x for x in adjacency[p] if x != index)
        done.update(seen)
        if (p, index) == (start, j) and len(path) == count:
            yield path


def geom_error(x, y):
    errors = [abs(x[4]-y[4]), abs(x[5]-y[5])]
    if x[0] == y[0] == 2:
        errors.append(abs(x[6]-y[6]))
    return errors


def main(root, maps, dest):
    p = BASE/'EXP269'
    raw = gzip.decompress((p/'ranges.json.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == json.loads((p/'counts.json').read_text())['rangesSHA256']
    joins = {(x[0], x[1]): x for x in json.loads(raw)['matches']}
    counts = Counter()
    hits, negative = [], []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        for s in f['streams']:
            b, i = s['data'], s['id']
            record = joins.get((d, i))
            if record is None:
                continue
            parsed = list(arrays(b, code))
            extra, _ = recover(b, code, parsed)
            options = [*parsed, *(r for r, _, _ in extra)]
            _, _, _, _, (a, z), _, _, rows = record
            receiver, = [r for r in options if r[:2] == (a, z)]
            target = [geometry(b, receiver, pair[1][0], pair[1][1])
                      for _, _, _, _, pair in rows]
            n = len(target)
            target_kinds = [row[0] for row in target]
            assert all(x[3] == y[2] for x, y in zip(target, target[1:]+target[:1]))
            for ar in options:
                if ar[1] >= a or sum(len(ar[k]) for k in (3, 4)) < n:
                    continue
                counts['earlierSketchArraysLargeEnough'] += 1
                for path in cycles(b, ar, n):
                    counts['earlierCyclesWithSameLength'] += 1
                    for rev in (False, True):
                        order = ([(k, slot, r, l, end, begin, c)
                                  for k, slot, l, r, begin, end, c in reversed(path)]
                                 if rev else path)
                        for j in range(n):
                            lookup = order[j:]+order[:j]
                            if [r[0] for r in lookup] != target_kinds:
                                continue
                            counts['rotationsWithSameKinds'] += 1
                            tests = [geom_error(x, y) for x, y in zip(lookup, target)]
                            if any(max(u) > TOL for u in tests):
                                negative.append([d[:8], i, ar[0], rev, j,
                                                 sum(max(u) <= TOL for u in tests)])
                                continue
                            counts['matchedLoopRotations'] += 1
                            counts['matchedSegments'] += n
                            counts['matchedEndpoints'] += 2*n
                            counts['matchedCentres'] += sum(r[0] == 2 for r in target)
                            counts['identicalEndpoints'] += sum(u==0 for v in tests for u in v[:2])
                            counts['identicalCentres'] += sum(len(v)==3 and v[2]==0 for v in tests)
                            radial, signed, dirs = [], [], []
                            for x, y in zip(lookup, target):
                                if x[0] == 2:
                                    radial.append(abs(y[4]-y[6])-abs(x[4]-x[6]))
                                else:
                                    p, q = x[5]-x[4], y[5]-y[4]
                                    unit = p/abs(p)
                                    signed.append(((y[4]-x[4])/unit).imag)
                                    dirs.append(abs(q/abs(q)-unit))
                            hits.append([d, i, ar[0], a, rev, j,
                                         max(max(v) for v in tests), max(map(abs, radial)),
                                         max(map(abs, signed)), max(dirs),
                                         [[x[0], x[1], y[1]] for x, y in zip(lookup, target)]])
    data = json.dumps(hits, separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(data, mtime=0))
    print(json.dumps(dict(counts=counts, failedRotations=negative,
                          results=[r[:-1] for r in hits],
                          rangesSHA256=hashlib.sha256(data).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
