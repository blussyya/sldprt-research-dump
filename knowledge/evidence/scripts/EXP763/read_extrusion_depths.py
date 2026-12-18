import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / f'EXP{n}') for n in (183, 203)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml


def marker(name):
    b = name.encode('ascii')
    return struct.pack('<3H', 65535, 1, len(b))+b


def u16(b, a):
    return struct.unpack_from('<H', b, a)[0]


def u32(b, a):
    return struct.unpack_from('<I', b, a)[0]


def named(b, a):
    assert b[a:a+3] == b'\xff\xfe\xff'
    size = b[a+3]
    assert size in (2, 3)
    end = a+4+2*size
    return b[a+4:end].decode('utf-16le'), end


A = {(d, i): (r, w) for d, i, r, w in json.loads((P/'EXP761/scope.json').read_text())}
B = {(d, i): (extrusion, feature, z) for d, i, extrusion, feature, _, z, *_ in
     json.loads((P/'EXP762/scope.json').read_text())}
N = {(d, i): v for d, i, *v in json.load(open(sys.argv[3]))}
assert A.keys() == B.keys() == N.keys()

display_handle = marker('moFeatureDimHandle_c')
parallel = marker('ParallelPlaneDistanceDim_c')
from_end = marker('moFromEndSpec_c')
extrude = marker('moExtrusion_c')
profile = marker('moProfileFeature_c')
counts = Counter()
out = []
seen = set()
for f in inputs(*map(Path, sys.argv[1:3])):
    d = f['sha']
    if d in seen or not any(d.startswith(k[0]) for k in A):
        continue
    seen.add(d)
    kw = next(s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB'))
    names = {(int(n.get('id')), n.get('Name')) for n in xml(kw) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i = s['id']
        k = d[:8], i
        if k not in A:
            continue
        assert f['version'] == 9000
        b, top = s['data'], B[k][0]
        assert b.startswith(extrude, top)
        offsets = dict((p, j) for p, _, j, name in candidates(b, features_tag(b)) if (j, name) in names)
        assert offsets[top+len(extrude)] == B[k][1]
        start = B[k][2]
        end = b.index(from_end, start, start+5000)
        marker_at = b.index(parallel, start, end)
        h = b.index(display_handle, start, marker_at)
        assert marker_at == h+len(display_handle)+67
        assert b.find(parallel, marker_at+1, end) < 0
        pos = marker_at+len(parallel)
        form, fields = A[k]
        profile_tag = u16(b, form[0]+len(profile))
        length_tag = u16(b, fields[1][0]+6)
        assert 0x8000 <= length_tag < 0xffff and 0x8000 <= profile_tag < 0xffff
        assert (u32(b, pos), u16(b, pos+4), u16(b, pos+6)) == (1, length_tag, profile_tag)
        name, q = named(b, pos+8)
        assert name in ('t1', '#t1')
        assert u32(b, q+8) == 0xffffffff
        at = q+18
        v = struct.unpack_from('<d', b, at)[0]
        assert math.isfinite(v) and v > 0
        controls = [struct.unpack_from('<d', b, j)[0] for j in (at-2, at+2)]
        counts[name] += 1
        out.append([d[:8], i, *N[k], [v, *controls, [h, marker_at, at, end]]])
assert len(out) == 27 and counts == {'t1':25, '#t1':2}
print(json.dumps(sorted(out), indent=2))
