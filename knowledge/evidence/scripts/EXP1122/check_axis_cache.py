"""Compare the older end-spec lead with the independently read axis."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B / 'EXP183'))
from arrays import inputs

T = 1e-9
A = 1e-10


def sub(a, b):
    return [x-y for x, y in zip(a, b)]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def unoriented(a, b):
    return min(math.dist(a, b), math.dist(a, [-v for v in b]))


def point_line(p, q, axis):
    v = sub(p, q)
    along = dot(v, axis)
    return math.hypot(*(x-y*along for x, y in zip(v, axis)))


def main(root, maps, geometry):
    data = json.loads(geometry.read_text())
    cases = defaultdict(list)
    groups = defaultdict(Counter)
    rows = []
    f = next(x for x in inputs(root, maps) if x['sha'] == data['file'])
    for q in data['cases']:
        cases[q['stream']].append(q)
    for s in f['streams']:
        b = s['data']
        peers = cases.pop(s['id'], [])
        for q in peers:
            end, _ = q['endSpec']
            start = end-49
            p = struct.unpack_from('<3d', b, start)
            v = struct.unpack_from('<3d', b, start+24)
            C, D = q['base'], q['axis']
            axis_error = unoriented(v, D)
            anchor_error = math.dist(p, C)
            radial = point_line(p, C, D)
            opposite = int(dot(v, D) < 0)
            shifted = []
            for sh in (-4, -2, 2, 4):
                values = struct.unpack_from('<6d', b, start+sh)
                shifted.append([math.dist(values[:3], C) <= T,
                                unoriented(values[3:], D) <= A])
            others = [r for r in peers if r is not q]
            other = [r['feature'] for r in others if math.dist(p, r['base']) <= T and
                     unoriented(v, r['axis']) <= A]
            counts = groups[q['feature']]
            counts['records'] += 1
            counts['axis'] += axis_error <= A
            counts['opposite'] += bool(opposite)
            counts['mouth'] += anchor_error <= T
            counts['onAxis'] += radial <= T
            counts['otherMouth'] += bool(other)
            counts['axisShifted'] += sum(x[1] for x in shifted)
            counts['pairShifted'] += sum(x[0] and x[1] for x in shifted)
            rows.append(dict(stream=s['id'], feature=q['feature'], at=start, end=end-1,
                             axisError=axis_error, mouthError=anchor_error, axialLineError=radial,
                             opposite=opposite, shifted=shifted, alternativeFeatures=other))
    assert not cases
    assert sum(q['records'] for q in groups.values()) == 150
    report = dict(file=data['file'], code=data['save'], groups=groups, rows=rows)
    print(json.dumps(report, sort_keys=True, indent=1))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
