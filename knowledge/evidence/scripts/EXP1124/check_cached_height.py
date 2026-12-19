"""Compare the scalar before the cache point with the sketch's cone height."""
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


def main(root, maps, source, native):
    geometry = json.loads(source.read_text())
    truth = {(r['stream'], r['feature']) for r in json.loads(native.read_text())['cases'] if r['match']}
    wanted = defaultdict(list)
    for q in geometry['cases']:
        wanted[q['stream']].append(q)
    part = next(f for f in inputs(root, maps) if f['sha'] == geometry['file'])
    groups, out = defaultdict(Counter), []
    for s in part['streams']:
        b = s['data']
        for q in wanted.pop(s['id'], ()):
            a = q['endSpec'][0]-57
            x = struct.unpack_from('<d', b, a)[0]
            assert math.isfinite(x) and x > 0
            h = math.dist(q['apex'], q['base'])
            err = abs(x-h)
            controls = [abs(x-q['radius']), abs(x-2*q['radius']),
                        abs(x-math.hypot(q['radius'], h)), abs(x+h)]
            shifts = [abs(struct.unpack_from('<d', b, a+j)[0]-h) <= T for j in (-4, -2, 2, 4)]
            state = (s['id'], q['feature']) in truth
            C = groups[q['feature']]
            C['records'] += 1
            C['height'] += err <= T
            C['withNativeState'] += state
            C['heightWithState'] += state and err <= T
            C['shifted'] += sum(shifts)
            out.append(dict(stream=s['id'], feature=q['feature'], at=a, residualMetres=err,
                            radiusControl=controls[0] <= T, diameterControl=controls[1] <= T,
                            slantControl=controls[2] <= T, oppositeSignControl=controls[3] <= T,
                            shifted=shifts, nativeState=state))
    assert not wanted
    print(json.dumps(dict(file=part['sha'], groups=groups, rows=out), sort_keys=True, indent=1))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
