import gzip
import json
import math
import struct
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / f'EXP{v}') for v in (225, 213, 192, 203)]
from placements import close, inputs, planes, pose
from chains import closed, entities
from arrays import arrays
from virtual import recover
from feature_nodes import candidates, features_tag, xml


def literal(name):
    b = name.encode('ascii')
    return struct.pack('<3H', 65535, 1, len(b)) + b


def read_dimensions(b, scope, node_tag, points):
    expected = (literal('sgPntPntDist'), literal('moLengthParameter_c'))
    tags = [None, None]
    groups = {}
    for a, end in scope:
        k = a
        for j, l in enumerate(expected):
            if b.startswith(l, k):
                assert not groups
                k += len(l)
            else:
                t = struct.unpack_from('<H', b, k)[0]
                assert 0x8000 <= t < 0xffff and groups
                if tags[j] is None:
                    tags[j] = t
                assert t == tags[j]
                k += 2
            if j == 0:
                assert struct.unpack_from('<I', b, k)[0] == 0
                k += 4
        assert struct.unpack_from('<H', b, k)[0] == node_tag
        k += 2
        assert b[k:k+3] == b'\xff\xfe\xff'
        units = b[k+3]
        assert 0 < units < 16
        name = b[k+4:k+4+2*units].decode('utf-16le')
        k += 4 + 2*units
        assert struct.unpack_from('<I', b, k+8)[0] == 0xffffffff
        val = struct.unpack_from('<d', b, k+18)[0]
        k += 47
        typ, n, word = struct.unpack_from('<IHH', b, k)
        assert typ == 1 and n == 2 and word in (0, 1)
        assert (name == 'D1') == (word == 1)
        k += 14
        tags0 = [struct.unpack_from('<H', b, x)[0] for x in (k, k+12)]
        assert tags0[0] == tags0[1] and 0x8000 <= tags0[0] < 0xffff
        compare = [struct.unpack_from('<HiI', b, x+2) for x in (k, k+12)]
        assert all(j < len(points) and last == 0 and zero == -1 for j, zero, last in compare)
        slots = tuple(j for j, _, _ in compare)
        assert k+24 == end
        assert word not in groups.setdefault(slots, {})
        groups[slots][word] = abs(math.dist(*(points[j] for j in slots)) - val) <= 1e-9
    assert len(groups) == 2
    assert all(g == {0: True, 1: False} for g in groups.values())


scope_file = Path(__file__).with_name('scope.json')
scope = {(d, i): (p, D) for d, i, p, D in json.loads(scope_file.read_text())}
all_chains = json.load(gzip.open(P/'EXP213/ranges.json.gz', 'rt'))
all_poses = json.load(gzip.open(P/'EXP225/ranges.json.gz', 'rt'))
out = []
seen = set()
for f in inputs(*map(Path, sys.argv[1:3])):
    digest = f['sha']
    if digest in seen or not any(digest.startswith(d) for d, _ in scope):
        continue
    seen.add(digest)
    S = {s['name']: s for s in f['streams']}
    k = next(s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB'))
    named = {(int(n.get('id')), n.get('Name')) for n in xml(k) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i = s['id']
        d = digest[:8]
        row = scope.get((d, i))
        if not row:
            continue
        assert f['version'] == 9000
        b = s['data']
        p, distances = row
        top, feature, sketch, start, stop, extrude, footer_code, _ = p
        profile = literal('moProfileFeature_c')
        extrusion = literal('moExtrusion_c')
        assert b.startswith(profile, top) and b.startswith(extrusion, stop)
        key = dict((a, j) for a, _, j, name in candidates(b, features_tag(b)) if (j, name) in named)
        assert key[top+len(profile)] == feature and key[stop+len(extrusion)] == extrude
        node_tag = struct.unpack_from('<H', b, top+len(profile))[0]
        assert struct.unpack_from('<iIIHHI', b, start) == (-1, 0, footer_code, 1, 0, 0)
        assert stop == start+20
        a = list(arrays(b, f['version']))
        extra, _ = recover(b, f['version'], a)
        a += [e[0] for e in extra]
        most = [r for r in a if r[0] == sketch+2]
        assert len(most) == 1
        r = most[0]
        pts = [struct.unpack_from('<2d', b, q[3]+2) for q in r[2]]
        read_dimensions(b, distances, node_tag, pts)
        ch = [v for v in all_chains if v[0] == digest and v[1] == i and v[6] == r[0]]
        assert len(ch) == 1 and len(ch[0][-1]) == 4
        chain = ch[0]
        E, _ = entities(b, r)
        ids = chain[-1]
        assert closed(ids, E)
        poses = [v for v in all_poses if v[0] == digest and v[1] == i and chain[5] < v[2] < chain[5]+120]
        assert len(poses) == 1
        pl = poses[0]
        assert pl[7] == start
        _, idx, _, _, flag, R, T, _, z, _ = pose(b, pl[4], f['version'])
        assert flag and z == start
        name = s['name']
        O, N, R0, T0 = planes(S[name.rsplit('-', 1)[0]+'-LWDATA'], f['version'])[idx]
        assert close(R, R0) and close(T, T0)
        edges = [E[j][0] for j in ids]
        slots = sorted({j for e in edges for j in e})
        assert len(slots) == 4
        xy = [pts[j] for j in slots]
        out.append([d, i, name, [pl[2], pl[7], idx], O, N, R, T, slots, xy, edges])
assert len(out) == len(scope) == 27
print(json.dumps(sorted(out), indent=2))
