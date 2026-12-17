"""EXP-400. Check reference-dimension placements against counted spatial points."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP183'))
from arrays import inputs, u32

EPS = 1e-9
MARK = b'\xff' * 8


def triple(data, start):
    return struct.unpack_from('<3d', data, start)


def apply(matrix, local, shift):
    return tuple(sum(a * (b - c) for a, b, c in zip(row, local, shift)) for row in matrix)


def nearest(targets, p):
    if not all(math.isfinite(x) for x in p):
        return []
    return [i for i, x in targets if math.dist(x, p) <= EPS]


def main(fixtures, maps, point_ranges, dimensions, out):
    points = {}
    for d, i, c, a, z, rows in json.loads(gzip.decompress(point_ranges.read_bytes())):
        if len(rows) == 52:
            assert (d,i) not in points
            points[d,i] = rows
    refs = {}
    for d, i, code, _, _, _, n, selector, detail in json.loads(gzip.decompress(dimensions.read_bytes())):
        if code == 7000 and selector == 2:
            assert (d, i) not in refs and detail[-1] == n + 12
            refs[d, i] = n + 12
    counts = Counter()
    evidence = []
    for f in inputs(fixtures, maps):
        for s in f['streams']:
            key = f['sha'], s['id']
            if key not in refs or key not in points:
                continue
            data = s['data']
            start = refs.pop(key)
            target = [(r[2],triple(data,r[0]+84)) for r in points.pop(key) if r[2] != 0xffffffff]
            limit = min(start + 32768, len(data))
            short_tag = None
            for m in re.finditer(re.escape(MARK), data[start:limit]):
                at = start + m.start() - 1337
                if at < start or at + 565 >= limit:
                    continue
                if u32(data, at - 12) != 2:
                    counts['notSelectorTwo'] += 1
                    continue
                if at != start:
                    tag = struct.unpack_from('<H', data, at - 14)[0]
                    if not 0x8000 <= tag < 0xffff:
                        counts['badRepeatTag'] += 1
                        continue
                    if short_tag is None:
                        short_tag = tag
                    if tag != short_tag:
                        counts['badRepeatTag'] += 1
                        continue
                matrix = [triple(data,at+p) for p in (15,39,63)]
                if any(abs(math.hypot(*row)-1)>EPS for row in matrix):
                    counts['rowNormReject'] += 1
                    continue
                if any(abs(sum(a*b for a,b in zip(x,y))) > EPS
                       for j,x in enumerate(matrix) for y in matrix[:j]):
                    counts['orthogonalityReject'] += 1
                    continue
                t = triple(data,at+87)
                U = [triple(data,at+p) for p in (493,541)]
                expected = []
                controls = Counter()
                for j, (w,u,v) in enumerate(U):
                    q = apply(matrix,(u,v,w),t)
                    k = nearest(target,q)
                    expected.append(k)
                    counts['pair' + str(j)] += bool(k)
                    counts['unique' + str(j)] += len(k) == 1
                    counts['ambiguous' + str(j)] += len(k) > 1
                    controls['transposed'+str(j)] += bool(nearest(target,apply(list(zip(*matrix)),(u,v,w),t)))
                    controls['withoutShift'+str(j)] += bool(nearest(target,apply(matrix,(u,v,w),(0,0,0))))
                    controls['swapped'+str(j)] += bool(nearest(target,apply(matrix,(v,u,w),t)))
                counts.update(controls)
                counts['frames'] += 1
                counts['localFirstThirdIsZero'] += U[0][0] == 0
                evidence.append([*key, at, m.start()+start, expected, controls])
    assert not refs and not points
    raw = json.dumps(sorted(evidence),separators=(',',':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=counts,rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
