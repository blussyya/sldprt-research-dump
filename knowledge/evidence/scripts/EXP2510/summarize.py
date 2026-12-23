import collections
import functools
import json
import lzma
import operator
import sys
from pathlib import Path

root = Path(sys.argv[1])

def group(files):
    counts = collections.Counter()
    defs = collections.Counter()
    shifts = collections.Counter()
    totals = collections.Counter()
    files_by_kind = collections.defaultdict(set)
    h = set()
    for p in files:
        rows = json.loads(lzma.decompress(p.read_bytes()))['rows']
        for f in rows:
            assert f['h'] not in h
            h.add(f['h'])
            for source in ('base', 'delta'):
                x = f[source]
                counts.update(x['counts'])
                defs.update(x['definitions'])
                shifts.update({k: sum(v) for k, v in x['shifts'].items()})
                totals[source] += sum(x['counts'].values())
                for k in x['counts']:
                    files_by_kind[k.split(':')[0]].add(f['h'])
    by = collections.defaultdict(dict)
    for k, n in sorted(counts.items()):
        name, width, mask = k.split(':')
        mask = int(mask)
        assert name not in ('unknown', 'missing')
        by[name][k] = [n, defs[k], shifts[k]]
    out = {}
    for name, v in sorted(by.items()):
        masks = [int(k.split(':')[-1]) for k in v]
        intersection = functools.reduce(operator.and_, masks)
        width = collections.Counter()
        one = collections.Counter()
        for k, (n, _, s) in v.items():
            _, w, m = k.split(':')
            m = int(m)
            width[w] += n
            if m and m & (m - 1) == 0:
                one[str(m.bit_length() - 1)] += n
            if s:
                assert m == (1 << int(w)) - 1
        out[name] = dict(rows=sum(x[0] for x in v.values()),
                         files=len(files_by_kind[name]), widths=dict(width),
                         commonSlots=[i for i in range(24) if intersection & 1 << i],
                         oneHot=dict(one), definitions=sum(x[1] for x in v.values()),
                         shifted=sum(x[2] for x in v.values()), counts=v)
    return dict(files=len(h), totals=dict(totals), classes=out)

o = group([root/'proof-original.json.xz'])
n = group([root/f'proof-net-{i}.json.xz' for i in range(4)])
# One-hot roles must occur in at least one checked corpus and agree with all
# observed actual owners in either corpus where that type occurs.
roles = {'BODY': 2, 'FACE': 4, 'EDGE': 6, 'VERTEX': 7,
         'PLANE': 9, 'B_CURVE': 10, 'POINT': 11}
for name, slot in roles.items():
    assert sum(g['classes'].get(name, {}).get('oneHot', {}).get(str(slot), 0)
               for g in (o, n))
    for g in (o, n):
        if name in g['classes']:
            assert slot in g['classes'][name]['commonSlots']
assert o['files'] == 214 and n['files'] == 1000
print(json.dumps(dict(original=o, net=n, slots=roles), sort_keys=True, separators=(',', ':')))
