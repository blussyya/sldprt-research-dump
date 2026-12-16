"""EXP-180. Combine the stream ranges without mixing in expanded offsets."""
import gzip
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

base = Path(__file__).resolve().parent.parent
maps, output = map(Path, sys.argv[1:])
new = defaultdict(list)
versions = defaultdict(Counter)
families = Counter()
types = Counter()
files = {}
result = []
seen = set()


def load(n, name):
    p = base/f'EXP{n}'
    raw = gzip.decompress((p/(name+'.json.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest() == json.loads((p/'counts.json').read_text())[name+'SHA256']
    return json.loads(raw)


digest = hashlib.sha256()
for path in sorted(maps.glob('*.json.gz')):
    raw = gzip.decompress(path.read_bytes())
    digest.update(raw)
    f = json.loads(raw)
    assert f['sha']+'.json.gz' == path.name
    d = f['sha'][:8]
    assert d not in files
    files[d] = f
    c = versions[int(f['version'])]
    c['files'] += 1
    c['physical'] += f['size']
    c['streams'] += len(f['streams'])

assert digest.hexdigest() == json.loads((base/'EXP169/counts.json').read_text())['mapsSha256']
for d,i,expanded,items in load(177, 'ranges'):
    if not expanded:
        new[d,i].extend([a,z,'key.'+kind] for a,z,kind in items)
for n,prefix in [(179,'config.'), (180,'style.')]:
    for d,i,items in load(n, 'ranges'):
        new[d,i].extend([a,z,prefix+kind] for a,z,kind,*args in items)
gaps = {(d,i):v for d,i,v in load(180, 'remaining')}
for d,i,old in load(176, 'ledger'):
    f = files[d]
    stream = f['streams'][i]
    assert stream['id'] == i and (d,i) not in seen
    seen.add((d,i))
    counts = versions[int(f['version'])]
    spans = [row for row in old if row[2] != 'outside']
    spans.extend(new.pop((d,i), []))
    spans.extend([a,z,'outside'] for a,z in gaps.pop((d,i), []))
    spans.sort()
    cursor = 0
    for a,z,label in spans:
        assert cursor == a < z <= stream['n']
        cursor = z
        counts['extracted'] += z-a
        types[label] += z-a
        if label == 'outside':
            counts['outside'] += z-a
            families[stream['type']] += z-a
    assert cursor == stream['n']
    result.append([d,i,spans])
assert not new and not gaps
assert len(seen) == sum(c['streams'] for c in versions.values())
assert len(files) == json.loads((base/'EXP169/counts.json').read_text())['files']
raw = json.dumps(result, separators=(',', ':')).encode()
output.write_bytes(lzma.compress(raw, preset=5))
print(json.dumps(dict(ledgerSHA256=hashlib.sha256(raw).hexdigest(), byCode=versions,
                      byLabel=types, openByFamily=families), indent=2, sort_keys=True))
