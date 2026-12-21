"""Reconcile the audited blend pointer roles with the same 289 declared frames."""
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json, lzma, sys

base, output = map(Path, sys.argv[1:])
def verified(n, name):
    directory = base / f'EXP{n}'
    checks = dict(reversed(line.split(maxsplit=1)) for line in (directory / 'SHA256SUMS').read_text().splitlines())
    raw = (directory / name).read_bytes()
    assert sha256(raw).hexdigest() == checks[name]
    return lzma.decompress(raw) if name.endswith('.xz') else raw

raw = verified(1897, 'residual.ndjson.xz')
old = json.loads(verified(1897, 'summary.json'))
assert sha256(raw).hexdigest() == old['residualSHA256'] == '92df42c89eaf138757a0588afe7c98179f96cee76ea417e2b4c82aad1e4710cc'
frames = {}
for h, i, j, ranges in map(json.loads, raw.splitlines()):
    assert (h, i, j) not in frames
    frames[h, i, j] = ranges
assert len(frames) == old['frameCount'] == 289

fields = {f'{n}.{f}' for n in ('BLENDED_EDGE','BLEND_BOUND') for f in
          ('blend_type','boundary','end','geometric_owner','range','spine','start','surface','thumb_weight','blend')}
labels = {
    'BLENDED_EDGE.geometric_owner':(2,'localBlend.typedReciprocalSharedGeometryRingHead'),
    'BLENDED_EDGE.surface':(4,'localBlend.orderedTypedSupportPointerPair'),
    'BLENDED_EDGE.spine':(2,'localBlend.typedReciprocalSpinePointer'),
    'BLEND_BOUND.blend':(2,'localBlendBound.typedReciprocalBlendPointer'),
}
scoped = {k: {(a, b, f) for a, b, f, _ in spans if f in fields} for k, spans in frames.items()}
checked = {}
refused = 0
for row in json.loads(verified(1900, 'proof.xz')):
    key = tuple(row[k] for k in ('h', 'stream', 'frame'))
    assert key in frames and key not in checked
    roles = {}
    for a,b,field,value,_,role,_,controls in row['accepted']:
        assert (a,b) not in roles and not any(controls)
        assert labels[field]==(b-a,role)
        roles[a,b]=field,role
    missing={(a,b,f) for a,b,f,*_ in row['withheld']}
    assert len(missing)==len(row['withheld'])
    assert {(a,b,f) for (a,b),(f,_) in roles.items()} | missing == scoped[key]
    assert len(roles)+len(missing)==len(scoped[key])
    refused+=len(missing)
    checked[key]=roles
adds=defaultdict(list)
for h, i, j, rows in json.loads(verified(1900,'delta.json')):
    for a, b, label, n, kind in rows:
        field, role=checked[h,i,j].pop((a,b))
        assert label==role and n==1900 and kind=='plain'
        adds[h,i,j].append((a,b,field,'p',n))
assert set(checked)==set(frames) and not any(checked.values()) and refused==16

before, after, admitted = Counter(), Counter(), Counter()
with output.open('x') as f:
    for (h, i, j), ranges in frames.items():
        prior = [row[0] for row in ranges]
        assert ranges == sorted(ranges) and all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:]))
        slots = sorted(adds[h, i, j])
        assert all(a[1] <= b[0] for a, b in zip(slots, slots[1:]))
        local = defaultdict(list)
        for a, b, field, fmt, source in slots:
            v = bisect_right(prior, a) - 1
            assert v >= 0 and ranges[v][0] <= a < b <= ranges[v][1]
            assert ranges[v][2:] == [field, fmt]
            local[v].append((a, b))
            admitted[source] += b - a
        left = []
        for v, (a, b, field, fmt) in enumerate(ranges):
            before[field + '|' + fmt] += b - a
            cursor = a
            for first, last in local[v]:
                if cursor < first:
                    left.append([cursor, first, field, fmt])
                cursor = last
            if cursor < b:
                left.append([cursor, b, field, fmt])
        for a, b, field, fmt in left:
            after[field + '|' + fmt] += b - a
        f.write(json.dumps([h, i, j, left], separators=(',', ':')) + '\n')

assert admitted == {1900:24}
assert before == old['remainingByDeclaredField']
assert sum(before.values()) - sum(admitted.values()) == sum(after.values())
print(json.dumps(dict(before=sum(before.values()), remaining=sum(after.values()), frameCount=len(frames),
    priorSHA256=old['residualSHA256'], residualSHA256=sha256(output.read_bytes()).hexdigest(),
    addedByExperiment=admitted, remainingByDeclaredField=after), sort_keys=True, separators=(',', ':')))
