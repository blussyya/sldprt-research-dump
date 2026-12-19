"""Compare the named bore with the saved box along its archived axis."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 949)]
from arrays import inputs
from read_reference_plane_box import TAG, check

EPS = 1e-9


def bounds(b):
    found = set()
    for m in re.finditer(re.escape(TAG), b):
        q = m.end()
        result = check(b, q)
        if result is not None and result[0] > 0 and max(result[1:3]) <= 1e-12:
            xyz = struct.unpack_from('<9d', b, q+25)
            found.add((xyz[6:9], xyz[3:6]))
    return next(iter(found)) if len(found) == 1 else None


def clip(point, normal, box, nominal, radius):
    axes = [j for j, n in enumerate(normal) if abs(n) > 1e-12]
    if len(axes) != 1:
        return None, None, None
    axis, = axes
    n = normal[axis]
    lo, hi = box
    dist = math.hypot(*(max(a-x, 0., x-z) for j, (x, a, z) in enumerate(zip(point, lo, hi))
                        if j != axis))
    a, z = sorted(((lo[axis]-point[axis])/n, (hi[axis]-point[axis])/n))
    axial = max(a, nominal[0]), min(z, nominal[1])
    if axial[1]-axial[0] <= EPS:
        return None, None, None
    return (axial if dist <= EPS else None,
            axial if radius is not None and dist <= radius+EPS else None,
            axial)


def gap(a, b):
    return max(abs(x-y) for x, y in zip(a, b))


def root_rows(source):
    return json.loads(source.read_text())['rows']


def main(root, maps, poses, spans, diameters, native, target):
    centres = defaultdict(lambda: defaultdict(set))
    wanted = defaultdict(list)
    radii = defaultdict(set)
    witnesses = defaultdict(list)
    for p in root_rows(poses):
        slot = p['word']
        found = [x for x in p['samples'] if x[0] == slot]
        n = tuple(p['normal'])
        if len(found) != 1 or abs(math.hypot(*n)-1.) > 1e-12:
            continue
        point = tuple(found[0][3])
        centres[p['file'], p['stream'], p['nameAt']][point, n].add((p['child'], slot))
    for q in root_rows(spans):
        wanted[q['file'], q['stream']].append(q)
    for h, i, code, owner, at, kind, role, child, name, at_value, v, observed, agrees, face in root_rows(diameters):
        if agrees:
            radii[h, i, at, face, role].add(v/2)
    for f in json.loads(native.read_text()):
        h, i = f['file'], f['stream']
        for q in f['rows']:
            for s in q['spans']:
                k = h, i, q['at'], s['face'], s['role']
                for x in s['sources']:
                    if not x['flipped']:
                        witnesses[k].append(((x['child'], x['slot']), x['limitsMetres'], s['body'], s['stages']))
    counts = defaultdict(Counter)
    proof = []
    for f in inputs(root, maps):
        h = f['sha'][:8]
        config = {s['name']: s for s in f['streams'] if s['type'] == 'Config-N'}
        for s in f['streams']:
            i = s['id']
            jobs = wanted.pop((h, i), ())
            if not jobs:
                continue
            other = config.get(s['name'].removesuffix('-ResolvedFeatures'))
            box = bounds(other['data']) if other else None
            for q in jobs:
                key = h, i, q['nameAt']
                role = q['role']
                r = counts[role]
                r['input'] += 1
                if len(centres[key]) != 1:
                    r['noUniqueSourcePose'] += 1
                    continue
                if box is None:
                    r['noUniqueSourceBox'] += 1
                    continue
                (point, normal), = centres[key]
                if sum(abs(x) > 1e-12 for x in normal) != 1:
                    r['notAxisAligned'] += 1
                    continue
                tag = (*key, q['face'], role)
                if len(radii[tag]) != 1:
                    r['noUniqueSourceRadius'] += 1
                    continue
                radius, = radii[tag]
                choices = centres[key][point, normal]
                nominal = q['predictedLimitsMetres']
                from_span = q['observedLimitsMetres']
                same = [(lim, body, st) for k, lim, body, st in witnesses[tag] if k in choices
                        and any(gap(lim, known) <= EPS for known in from_span)]
                if not same:
                    r['noDirectNativeComparison'] += 1
                    continue
                r['tested'] += 1
                clip0 = clip(point, normal, box, nominal, radius)
                shifted_box = tuple(tuple(t+1e-6 for t in corner) for corner in box)
                clip_shifted = clip(point, normal, shifted_box, nominal, radius)
                def cmp(a):
                    return min((gap(a, lim) for lim, body, states in same), default=None) if a is not None else None
                e0 = cmp(nominal)
                r['nominalMatches'] += e0 <= EPS
                variants = []
                for k, c, shifted in zip(('centre', 'footprint', 'axialOnly'), clip0, clip_shifted):
                    e = cmp(c)
                    e_shifted = cmp(shifted)
                    exact = e is not None and e <= EPS
                    gain = exact and e0 > EPS
                    r[k+'Matches'] += exact
                    r[k+'Gains'] += gain
                    r[k+'LostMatches'] += not exact and e0 <= EPS
                    r[k+'Empty'] += c is None
                    r[k+'ShiftedBoxAlsoGains'] += gain and e_shifted is not None and e_shifted <= EPS
                    variants.append([c, e, e_shifted, gain])
                # Report saved body/state IDs, not the source or native world points.
                st = sorted(same, key=lambda v: (v[0], v[1], str(v[2])))
                proof.append([h,i,q['code'],q['owner'],q['nameAt'],q['face'],role,nominal,e0,variants,st])
    assert not wanted
    data = dict(counts=counts, rows=sorted(proof, key=lambda p: (p[:7], str(p[8:]))))
    target.write_bytes(lzma.compress(json.dumps(data, separators=(',',':'), sort_keys=True).encode()))
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
