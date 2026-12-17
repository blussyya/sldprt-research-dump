"""EXP-182. Check whether the modification time predicts the first four filler blocks."""
import calendar
import datetime
import gzip
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'EXP181'))
from blocks import Sequence, named

HERE = Path(__file__).resolve().parent.parent
stats = Counter()
by_code = defaultdict(Counter)
results = {}


def seconds(s):
    return calendar.timegm(datetime.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').timetuple())


def modified(data, row):
    targets = [s['id'] for s in row['streams'] if s['name'] == 'docProps/core.xml']
    if not targets:
        return []
    idx, = targets
    xml, = [zlib.decompress(data[p:z], -15) for p, z, k, *args in row['spans']
            if k == 'deflate' and args[0] == idx]
    assert b'<!DOCTYPE' not in xml
    return [seconds(e.text) for e in ET.fromstring(xml).iter() if e.tag.endswith('}modified')]


def try_time(t, data, checks):
    seq = Sequence(t)
    hits = []
    for offset in range(1, 65):
        test = Sequence(seq.state)
        if all(named(test, z-p, stamp)[0] == data[p:z] for p, z, stamp in checks):
            hits.append(offset)
        seq.draw()
    return hits


def measure(data, row, ranges):
    checks = []
    local = [p for p, _, k, *_ in row['spans'] if k == 'local']
    for p, z, kind, *_ in ranges[:4]:
        assert kind == 'local'
        q = next(x for x in local if x >= z)
        checks.append((p, z, data[q+10:q+14]))
    times = modified(data, row)
    if not times:
        return 'noTime'
    stats['multipleTimes'] += len(times) > 1
    latest = max(times)
    hits = try_time(latest, data, checks)
    assert len(hits) <= 1
    assert not try_time(latest+1, data, checks)
    if not hits:
        return 'noMatch'
    stats['matchBytes'] += sum(z-p for p, z, _ in checks)
    stats['firstMisses'] += not try_time(times[0], data, checks)
    return 'draw'+str(hits[0])


def main(root, maps):
    raw = gzip.decompress((HERE/'EXP181/ranges.json.gz').read_bytes())
    ref = json.loads((HERE/'EXP181/counts.json').read_text())
    assert hashlib.sha256(raw).hexdigest() == ref['rangesSHA256']
    blocks = json.loads(raw)
    for folder in ('new', 'online', 'original'):
        for path in sorted((root/('test files '+folder)).rglob('*')):
            if path.suffix.lower() != '.sldprt' or 'not-a-part' in path.parts:
                continue
            data = path.read_bytes()
            ident = hashlib.sha256(data).hexdigest()
            if ident not in blocks:
                continue
            row = json.loads(gzip.decompress((maps/(ident+'.json.gz')).read_bytes()))
            assert row['sha'] == ident and row['size'] == len(data)
            result = measure(data, row, blocks[ident])
            stats[result] += 1
            by_code[row['version']][result] += 1
            results[ident] = result
    assert len(results) == len(blocks) == 178
    print(json.dumps(dict(stats=stats, byCode=by_code, files=results), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
