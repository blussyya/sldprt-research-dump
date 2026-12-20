"""Assign only the checked literal precision slots in their native frame."""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

scope, previous, fast, destination = map(Path, sys.argv[1:])
sys.path[:0] = [str(previous), str(fast)]
import coverage as c
from check_audit_merge import incremental

p = json.loads(scope.read_text())
h = p['h']
code, _, _, _, streams = c.read(186, 'atlas')[h]
assert code == 16000 and p['config'] == 0
assert streams[0][0] == 'LocalBodies'
parts = streams[0][2]
base = {}
by_frame = {}
for v in p['frames']:
    j, = [j for j, part in enumerate(parts)
          if (part[0], part[4]) == (v['frameAt'], v['expandedLength'])]
    key = h[:8], 0, j
    assert j == v['section'] - 1 and not v['littleEndian']
    base[key] = parts[j][-1]
    by_frame[key] = v
for ex in c.ATLAS_DELTAS:
    for a, i, j, edits in c.checked(ex, 'delta'):
        key = a, i, j
        if key in base:
            base[key] = incremental(base[key], edits, by_frame[key]['expandedLength'])

out = []
named, prior = Counter(), Counter()
for key, v in sorted(by_frame.items()):
    own = []
    for f in v['spans']:
        a, z = f['start'], f['end']
        assert z - a == 8
        group = f['field']
        if group in ('EDGE.tolerance', 'VERTEX.tolerance', 'FACE.tolerance'):
            assert f['state'] == 'null sentinel' and f['wordBE'] == 'c2bc928f996e0000'
            label = 'nativePrecision.' + group + 'NullBE64'
        else:
            w = {'BODY.res_linear': '3e45798ee2308c3a', 'BODY.res_size': '408f400000000001'}
            assert f['state'] == 'positive' and f['wordBE'] == w[group]
            label = 'nativePrecision.' + group + 'BE64'
        rs = base[key]
        j = bisect_right(rs, a, key=lambda r: r[0]) - 1
        p0, p1, old, *_ = rs[j]
        assert p0 <= a < z <= p1
        if old == 'plain':
            named[label] += z-a
            own.append([a,z,label,1675,'plain'])
        else:
            prior[old] += z-a
    if own:
        out.append([*key,own])
assert sum(named.values()) + sum(prior.values()) == 3960
b = (json.dumps(out,separators=(',',':'))+'\n').encode()
destination.write_bytes(b)
print(json.dumps(dict(deltaSHA256=sha256(b).hexdigest(),bytesByNewLabel=named,
                      bytesByPreservedLabel=prior,refinedExpandedBytes=sum(named.values())),
                 sort_keys=True,separators=(',',':')))
