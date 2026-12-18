import gzip
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / f'EXP{n}') for n in (183, 192, 203, 213)]
from arrays import arrays, inputs
from virtual import recover
from feature_nodes import candidates, features_tag, xml


def literal(name):
    data = name.encode('ascii')
    return struct.pack('<3H', 65535, 1, len(data)) + data


def unpack(b, f, p):
    return struct.unpack_from('<'+f, b, p)


def wide(b, p):
    assert b[p:p+3] == b'\xff\xfe\xff'
    n = b[p+3]
    assert n < 255
    return p+4+2*n


def directions(actual, expected):
    return [step for step in (1, -1) if any(
        all(a == expected[(phase+step*j) % 4] for j, a in enumerate(actual))
        for phase in range(4))]


scope = {(d, i): row for d, i, *row in json.loads(Path(__file__).with_name('scope.json').read_text())}
profiles = {(d, i): r[2] for d, i, r, _ in json.loads((P/'EXP761/scope.json').read_text())}
caps = json.loads((P/'EXP761/checked_native_caps.json').read_text())
matches = {(d, i): next(q for q in a if q[0] == 'origin') for d, i, _, _, a in caps['rows']}
chain = {(d[:8], i): ids for d, i, _, _, _, _, sk, _, _, _, ids in
         json.load(gzip.open(P/'EXP213/ranges.json.gz', 'rt'))
         if (d[:8], i) in profiles and sk == profiles[d[:8], i]+2}
W = {(d, i): row for d, i, *row in json.load(open(sys.argv[3]))}
seen = set()
out = []
counts = Counter()
bits = defaultdict(set)
for f in inputs(*map(Path, sys.argv[1:3])):
    sha = f['sha']
    if not any(sha.startswith(d) for d, _ in scope) or sha in seen:
        continue
    seen.add(sha)
    s0 = next(s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB'))
    names = {(int(n.get('id')), n.get('Name')) for n in xml(s0) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        key = sha[:8], s['id']
        if key not in scope:
            continue
        assert f['version'] == 9000
        extrusion, feature, a, z, faces, box, indexes, klass = scope[key]
        b = s['data']
        spec = {k: (i, at) for k, i, at in klass}
        types = dict(face='moFaceRef_c', end='moEndFaceSurfIdRep_c', ref='moFR_c', from_='moFromSktEntSurfIdRep_c')
        types['from'] = types.pop('from_')

        def tag(kind, pos):
            i, first = spec[kind]
            marker = literal(types[kind])
            if pos == first:
                assert b.startswith(marker, pos)
                return pos+len(marker)
            assert first < pos and unpack(b, 'H', pos)[0] == 0x8000|i
            return pos+2

        def ref(pos):
            p0 = pos
            pos = tag('ref', pos)
            if p0 == spec['ref'][1]:
                e, p1, p2, mode, zero, stamp = unpack(b, 'HHHBHI', pos)
                assert 0x8000 <= e < 0xffff and p1 and p2 and mode in (2, 3) and not zero
                pos = wide(b, pos+13)
                pos = wide(b, pos+17)+12
            else:
                assert unpack(b, 'H', pos)[0] == indexes[1]
                pos += 2
            owner, stamp = unpack(b, 'II', pos)
            assert owner == feature
            return pos+8, stamp

        choice = literal('moPerBodyChooserData_c')
        assert b.startswith(choice, a) and unpack(b, 'H', a+len(choice))[0] == 2
        assert faces[0][0] == a+len(choice)+2 and faces[0][1] == faces[1][0] and faces[1][1] == z
        labels = []
        for n, (start, stop) in enumerate(faces):
            pos = tag('face', start)
            x, y, kind = unpack(b, 'III', pos)
            assert (x, y, kind) == (1, 0, 6)
            assert b[pos+20:pos+28] == b[pos+28:pos+36]
            pos = tag('end', pos+38)
            assert unpack(b, 'H', pos)[0] == 0
            pos, stamp = ref(pos+2)
            end, unknown = unpack(b, 'II', pos)
            assert end == n
            pos += 8
            sides = []
            for _ in range(4):
                pos = tag('from', pos)
                assert unpack(b, 'H', pos)[0] == 0
                pos, current_stamp = ref(pos+2)
                assert current_stamp == stamp
                sides.append(unpack(b, 'I', pos)[0])
                pos += 4
            assert pos+10 == stop and b[pos:pos+4] == bytes(4)
            labels.append(sides)
        keys = chain[key]
        K = list(arrays(b, f['version']))
        rescued, _ = recover(b, f['version'], K)
        K += [r[0] for r in rescued]
        src, = [r for r in K if r[0] == profiles[key]+2]
        L = dict(unpack(b, 'II', q[1]) for q in src[3])
        count2 = [L[p] for p in keys]
        for j, r in enumerate(labels):
            assert len(directions(r, keys)) == 1
            counts['P cycles'] += 1
            counts['secondary cycles'] += bool(directions(r, count2))
        assert directions(labels[0], labels[1]) == [-1]
        bs, be = box
        box_class = literal('moBBoxCenterData_c')
        assert z+4 == bs and b.startswith(box_class, bs)
        bp = bs+len(box_class)
        assert unpack(b, 'I', bp)[0] == 1
        box_bytes = b[bp+4:bp+36]
        bounds = tuple(unpack(b, '4d', bp+4))
        assert all(map(math.isfinite, bounds)) and bounds[-1] > 0
        n = unpack(b, 'H', bp+44)[0]
        assert n in (0,1)
        x = bp+46+4*n
        assert be == x+6 and unpack(b, 'IH', x) == (0, indexes[0])
        mask = dict((p, j) for p, _, j, label in candidates(b, features_tag(b)) if (j, label) in names)
        tagpos = extrusion+len(literal('moExtrusion_c'))
        assert mask.get(tagpos) == feature
        bits[key[0]].add(box_bytes)
        counts['checked boxes'] += 1
        target = matches[key]
        out.append([key[0], key[1], *W[key], keys, labels, target[2], target[3], target[5], bounds])
assert len(out) == len(scope) == 27 and counts['P cycles'] == 54 and counts['secondary cycles'] == 50
assert len(bits) == 2 and all(len(v) == 1 for v in bits.values())
print(json.dumps(sorted(out), indent=2))
