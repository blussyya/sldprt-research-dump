"""Check old revolve references against indexed axes and sketch lines."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B / f'EXP{n}') for n in (620, 814, 815)]
from read_revolved_controls import LR, body_width, tag
from read_legacy_revolution import arrays, candidates, features_tag, inputs, recover, xml
from reference_axis_spans import lightweight_axes

T = 1e-9
REF = tag('moCompRefAxis_c')


def line_offset(point, start, direction):
    v = [x-y for x, y in zip(point, start)]
    t = sum(a*b for a, b in zip(v, direction))
    return math.dist(v, [x*t for x in direction])


def unit(p, q):
    L = math.dist(p, q)
    assert L > T
    return [(y-x)/L for x, y in zip(p, q)]


def main(root, maps, data, ranges):
    geometry = json.loads(data.read_text())
    part = next(f for f in inputs(root, maps) if f['sha'] == geometry['file'])
    sample = defaultdict(list)
    for r in geometry['cases']:
        sample[r['stream']].append(r)
    shape = defaultdict(list)
    for d, i, fields in json.loads(lzma.decompress(ranges.read_bytes())):
        if part['sha'].startswith(d):
            shape[i].append({label: a for a, _, label in fields})
    key = next(s for s in part['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB'))
    identity = {(int(x.get('id')), x.get('Name')) for x in xml(key) if x.get('id') and x.get('Name')}
    code = part['version']
    C = Counter()
    out = []
    for s in part['streams']:
        W = sample.pop(s['id'], [])
        if not W:
            continue
        b = s['data']
        lw = next(q['data'] for q in part['streams'] if q['name'] == s['name'].rsplit('-', 1)[0]+'-LWDATA')
        prior = [(a, j, n) for a, _, j, n in candidates(b, features_tag(b)) if (j, n) in identity]
        node = {j: (a, prior[k+1][0] if k+1 < len(prior) else len(b), n)
                for k, (a, j, n) in enumerate(prior)}
        axis = {q[0]: q[1:] for q in lightweight_axes(lw)}
        literal = b.index(LR+REF)+len(LR+REF)
        unitWidth = 2+body_width(code)
        body = b[literal:literal+unitWidth]
        assert code == 9000 and unitWidth == 45 and b[literal+2:literal+6] == b'\x02\0\0\0'
        literalId = struct.unpack_from('<I', b, literal+unitWidth)[0]
        assert literalId == 80 and literalId in axis and axis[literalId][0] == node[literalId][2]
        known_arrays = list(arrays(b, code))
        extras, _ = recover(b, code, known_arrays)
        all_arrays = known_arrays+[q[0] for q in extras]
        wrappers = set()
        types = defaultdict(set)
        for q in W:
            feature = q['feature']
            start, end = q['featureTag'], q['endSpec'][0]
            m, = re.finditer(re.escape(body), b[start:end])
            p = start+m.start()
            wrap, slot = struct.unpack_from('<HH', b, p-4)
            assert all(0x8000<=x<0xffff for x in (wrap, slot))
            t = p+unitWidth
            owner = struct.unpack_from('<I', b, t)[0]
            assert node[owner][0] < start
            shifted = [b[p+sh:p+sh+unitWidth] == body for sh in (-4, -2, 2, 4)]
            assert not any(shifted)
            wrappers.add(wrap)
            fields = [p-4, p, t, t+8]
            L, *X = struct.unpack_from('<7d', b, end-57)
            point, direction = X[:3], X[3:]
            details = {}
            if feature == 105:
                assert owner == 77 and axis[owner][0] == node[owner][2] and slot == wrap+2
                types['referenceAxis'].add(slot)
                own, peer = axis[owner], axis[178]
                assert peer[0] == node[178][2]
                lengths = []
                for j, A in ((owner, own), (178, peer)):
                    name, a, z, Q, D, mid = A
                    found = [E for E in shape[s['id']] if node[j][0] < E['startXYZ'] < node[j][1]]
                    assert len(found) <= 1
                    if found:
                        V = found[0]
                        coords = [struct.unpack_from('<3d', b, V[k]) for k in ('startXYZ','endXYZ','directionXYZ')]
                        assert max(math.dist(x, y) for x, y in zip(coords, (a, z, D))) <= T
                    lengths.append([j, abs(L-math.dist(a, z)), math.dist(point, a),
                                    math.dist(direction, D), line_offset(q['base'], a, D), bool(found)])
                a, z = lengths
                assert z[1] <= T and z[2] <= T and z[3] <= 1e-10
                assert a[3] <= 1e-10 and a[4] <= T
                C['referenceAxis'] += 1
                C['linkedVector'] += a[3] <= 1e-10
                C['linkedPointAndLength'] += a[1] <= T and a[2] <= T
                C['sameGeometryAsAxis178'] += 1
                C['linkedFeatureGeometry'] += a[-1]
                C['peerFeatureGeometry'] += z[-1]
                details.update(namedPointAndLength=(a[1] <= T and a[2] <= T), axisMatches=lengths)
            else:
                assert owner == q['sketch'] and owner not in axis
                types['sketch'].add(slot)
                u, v, _ = node[owner]
                A, = [g for g in all_arrays if u<g[0]<g[1]<v]
                keyAt = t+20
                key = struct.unpack_from('<I', b, keyAt)[0]
                assert key == q['axisP'] and b[t+12:t+16] == b'\xff'*4
                line, = [o for o in A[3] if struct.unpack_from('<I', b, o[1])[0] == key]
                indices = struct.unpack_from('<HH', b, line[3])
                vals = [struct.unpack_from('<2d', b, A[2][j][3]+2) for j in indices]
                length = math.dist(*vals)
                assert abs(length-L) <= T and math.dist(q['base'], point) <= T
                err = math.dist(direction, [-x for x in q['axis']])
                assert err <= 1e-10
                keyControls = [struct.unpack_from('<I', b, keyAt+j)[0] == key for j in (-4,-2,2,4)]
                C['sketchLine'] += 1
                for j, match in zip((-4,-2,2,4), keyControls):
                    C['keyShift'+str(j)] += match
                details.update(lineKeyAt=keyAt, lineKey=key, keyControls=keyControls, lengthResidual=abs(length-L),
                               directionResidual=err)
            out.append(dict(stream=s['id'], feature=feature, fields=fields, owner=owner, shifted=shifted, cacheAt=end-57,
                            wrapperTag=wrap, handleTag=slot, **details))
        assert len(wrappers) == 1 and set(types) == {'referenceAxis','sketch'}
        assert all(len(value) == 1 for value in types.values()) and len(set.union(*types.values())) == 2
    assert not sample and C['sketchLine'] == 125 and C['referenceAxis'] == 25
    print(json.dumps(dict(file=part['sha'], save=code, counts=C, rows=out), sort_keys=True, indent=1))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
