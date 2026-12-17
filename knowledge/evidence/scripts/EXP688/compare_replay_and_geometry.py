"""Join archive boundaries to sketch point and native loop checks."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(Path(path).read_text())


def main(replay, points, supports, native):
    vertex_rows = read(replay)['vertices']
    point_rows = read(points)['rows']
    face_rows = read(supports)
    native_rows = read(native)
    points = {(r[0][:8], r[2], r[6]): r for r in point_rows}
    incidence = {(r[0], r[2], r[5]): r for r in native_rows['rows']}
    counts = Counter()
    witnesses = []
    for d, code, wrapper, at, start, end, order, ident, sec, tail, stop, word in vertex_rows:
        q = points[d, code, at]
        r = incidence[d, code, at]
        assert r[1] == q[1]
        assert stop-q[8] == -(21 if code == 9000 else 29)
        native_loop = sorted((x[0], x[1], x[2], x[3], x[4], x[5])
                             for x in r[15] if x[6])
        assert any(x[0] != 'final' for x in native_loop)
        assert not any(y[0] == 'final' for y in r[12])
        assert not r[14]
        counts[f'code{code}'] += 1
        counts[order] += 1
        counts[f'unknownHeaderWord{word}'] += 1
        witnesses.append([d, q[1], code, wrapper, at, start, end, ident, sec, tail, stop,
                          q[7], q[8], native_loop])
    print(json.dumps(dict(counts=counts, allSupportFaces=face_rows['stats'],
                          allReceivingVertices=native_rows['counts'],
                          rows=sorted(witnesses)), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*sys.argv[1:])
