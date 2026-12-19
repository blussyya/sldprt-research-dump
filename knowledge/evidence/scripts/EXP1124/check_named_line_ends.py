"""Read the selected sketch line before comparing its cached copy."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP815'))
from read_revolved_controls import (PARTS, R, LR, END, T, arrays, body_width, candidates,
                                    features_tag, inputs, planes, pose, recover, unit, u16, u32, xml)


def main(root, maps):
    rows = []
    totals = Counter()
    for f in inputs(root, maps):
        digest, code = f['sha'], f['version']
        if digest[:8] not in PARTS:
            continue
        s, = [s for s in f['streams'] if s['type'] == 'Config-N-ResolvedFeatures' and R in s['data']]
        b = s['data']
        lw = s['name'].rsplit('-', 1)[0]+'-LWDATA'
        lp = planes(next(v for v in f['streams'] if v['name'] == lw), code)
        kw = next(q for q in f['streams'] if q['type'] in ('KeyWords', 'KeyWords__ZLB'))
        names = {(int(x.get('id')), x.get('Name')): x.tag for x in xml(kw)
                 if x.get('id') and x.get('Name')}
        indexed = [(a, j, names[j, n]) for a, _, j, n in candidates(b, features_tag(b)) if (j, n) in names]
        node = b.index(R)+len(R)
        feature, = [j for a, j, _ in indexed if a == node]
        child_at, child, kind = max(q for q in indexed if q[0] < node)
        assert kind == 'Sketch'
        regular = list(arrays(b, code))
        extra, _ = recover(b, code, regular)
        sketch, = [q for q in regular+[v[0] for v in extra] if child_at < q[0] < q[1] < node]
        frames = []
        for m in re.finditer(b'\x02\x00\x00\x00', b[sketch[1]:node]):
            p = sketch[1]+m.start()
            try:
                F = pose(b, p, code)
            except (AssertionError, IndexError, struct.error):
                continue
            if F[1] in lp and F[5:7] == lp[F[1]][2:]:
                frames.append(F)
        frame, = frames
        O, _, M, _ = lp[frame[1]]
        ref = b.index(LR, node)+len(LR)
        t = ref+4+body_width(code)
        assert u32(b, ref+4) == 2 and u32(b, t) == child and b[t+12:t+16] == b'\xff'*4
        key = u32(b, t+16+(4 if code >= 7000 else 0))
        line, = [o for o in sketch[3] if u32(b, o[1]) == key]
        ends = struct.unpack_from('<HH', b, line[3])
        world = []
        for index in ends:
            p = sketch[2][index][3]+2
            x, y = struct.unpack_from('<2d', b, p)
            world.append(tuple(O[k]+M[3*k]*x+M[3*k+1]*y for k in range(3)))
        X0, X1 = world
        A = unit(X0, X1)
        z = b.index(END, ref)
        want = (math.dist(X0, X1), *X0, *A)

        def compare(shift):
            calc = struct.unpack_from('<7d', b, z-57+shift)
            return (abs(want[0]-calc[0]), math.dist(want[1:4], calc[1:4]), math.dist(want[4:], calc[4:]))

        err = compare(0)
        control = [compare(shift) for shift in (-4, -2, 2, 4)]
        fits = [x <= T and y <= T and z <= 1e-10 for x, y, z in control]
        assert err == (0.0, 0.0, 0.0) and not any(fits)
        totals['matches'] += 1
        totals['shifted'] += sum(fits)
        rows.append(dict(file=digest, code=code, stream=s['id'], feature=feature, sketch=child,
                         axisKey=key, at=z-57, end=z-1, residuals=err, wrongEndpoint=math.dist(X1, X0),
                         wrongDirection=math.hypot(*(2*x for x in A)), shifted=fits))
    assert len(rows) == 8
    print(json.dumps(dict(totals=totals, rows=rows), sort_keys=True, indent=1))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
