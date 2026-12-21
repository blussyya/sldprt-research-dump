"""Reconcile the individually witnessed chart proposal with the same 289 declared frames."""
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

raw = verified(1888, 'residual.ndjson.xz')
old = json.loads(verified(1888, 'summary.json'))
assert sha256(raw).hexdigest() == old['residualSHA256'] == '21c058180bb330650c0b9755ffe5a4e64cadab438da3e0c915262a36e18419d8'
frames = {}
for h, i, j, ranges in map(json.loads, raw.splitlines()):
    assert (h, i, j) not in frames
    frames[h, i, j] = ranges
short = {(h[:8], i, j): (h, i, j) for h, i, j in frames}
assert len(frames) == len(short) == old['frameCount'] == 289
matched = {}
roles = defaultdict(set)
targets = {(h,i,j,c):(a,b,n,where,reason) for h,i,j,c,_,_,_,a,b,n,_,_,where,reason
           in json.loads(verified(1885,'scope.json'))['targets']}
proof = json.loads(verified(1890,'proof.json'))
assert not any(v for k,v in proof['counts'].items() if k.endswith('control overlaps'))
for h, i, j, c, row, side, role, col, sign, turn, model, result, carrier in proof['nonExcluded']:
    a,b,n,admitted,why=targets[h,i,j,c]
    assert b-a==n*32 and 0<=row<n and side in admitted and col==2*side+role and sign==1
    if why!='zero':
        assert result=='exact'
        continue
    assert result=='strict'
    key=h,i,j,c,side; roles[key].add(role)
    point=a+32*row+8*col
    label=f'intersectionData.sampledSupport{side}Component{role}BE64'
    assert matched.setdefault((key,point),label)==label
expected={}
for (key, point), label in matched.items():
    if roles[key]!={0,1}:continue
    short_key=key[:3]
    assert expected.setdefault((short_key,point),label)==label
adds=defaultdict(list)
for h,i,j,rows in json.loads(verified(1890,'delta.json')):
    for a,b,label,n,flag in rows:
        assert expected.pop(((h,i,j),a))==label and b-a==8 and n==1890 and flag=='plain'
        adds[short[h,i,j]].append((a,b,'INTERSECTION_DATA.values','f',n))
assert len(expected)==2
for (k,a),_ in expected.items():
    assert all(z<=a or a+8<=b for b,z,*_ in frames[short[k]])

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

assert admitted == {1890:1808}
assert before == old['remainingByDeclaredField']
assert sum(before.values()) - sum(admitted.values()) == sum(after.values())
print(json.dumps(dict(before=sum(before.values()), remaining=sum(after.values()), frameCount=len(frames),
    priorSHA256=old['residualSHA256'], residualSHA256=sha256(output.read_bytes()).hexdigest(),
    addedByExperiment=admitted, remainingByDeclaredField=after), sort_keys=True, separators=(',', ':')))
