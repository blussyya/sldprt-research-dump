"""EXP-177. Walk the VisualStates key table and compare the strings to ResolvedFeatures."""
import gzip
import hashlib
import json
import re
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE/'EXP170'))
from names import inputs

tag = re.compile(rb'\xff\xfe\xff[\x24\x2b]')
syntax = re.compile(r'(?:COPIED-)?[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}')
stats = Counter()
tests = Counter()
families = Counter()
open_bytes = Counter()
sources = Counter()
failures = Counter()
codes = Counter()
records = []
unused = []
visual = ('VisualStates', 'VisualStates__ZLB')
features = ('Config-N-ResolvedFeatures', 'Config-N-DownstreamIdData')


def keys(b):
    for hit in tag.finditer(b):
        a = hit.start()
        z = a + 4 + b[a+3]*2
        if z > len(b) or any(b[a+5:z:2]) or not b[a+4:z:2].isascii():
            continue
        key = b[a+4:z:2].decode('ascii')
        if syntax.fullmatch(key):
            yield a, z, key


def table(b, offset):
    # Offsets are bytes. Read the count and the two-byte values little-endian.
    n, = struct.unpack_from('<I', b, offset)
    cursor = offset + 4
    assert 0 < n <= (len(b)-cursor)//78
    last = ''
    items = []
    for _ in range(n):
        assert tag.match(b, cursor)
        end = cursor+4+2*b[cursor+3]
        key = b[cursor+4:end].decode('utf-16le')
        assert syntax.fullmatch(key) and key > last
        word, = struct.unpack_from('<H', b, end)
        assert 0 < word < 32768
        items.append((cursor, end, key, word))
        last = key
        cursor = end + 2
    assert cursor == len(b)
    return items


def damage(b, offset, items):
    def reject(data, reason):
        try:
            table(data, 0)
        except (AssertionError, UnicodeDecodeError, struct.error):
            tests[reason] += 1
        else:
            raise AssertionError(reason)
    raw = b[offset:]
    reject(raw[:-1], 'truncate')
    for shift in (-1, 1):
        reject(struct.pack('<I', len(items)+shift)+raw[4:], 'count'+str(shift))
    if len(items) > 1:
        mid = items[0][1]+2-offset
        end = items[1][1]+2-offset
        reject(raw[:4]+raw[mid:end]+raw[4:mid]+raw[end:], 'swap')


def visual_rows(b, rows, family):
    assert bool(rows) == (b'moFaceRef_c' in b)
    if not rows:
        assert b[-8:] == bytes(8)
        stats[family+'.emptyCandidate'] += 1
        return [], set()
    offset = rows[0][0]-4
    assert offset >= 4 and b[offset-4:offset] == bytes(4)
    items = table(b, offset)
    assert [row[:3] for row in items] == rows
    damage(b, offset, items)
    stats[family+'.tables'] += 1
    stats[family+'.keys'] += len(items)
    words = {v for _,_,_,v in items}
    stats[family+'.repeats'] += len(words) < len(items)
    stats[family+'.prefixed'] += sum(k.startswith('COPIED-') for _,_,k,_ in items)
    return [[offset, offset+4, 'count']]+[[a, z+2, 'entry'] for a,z,k,v in items], {k for _,_,k,v in items}


def scan(f, prior):
    d = f['sha'][:8]
    assignments = {}
    lookup = set()
    matches = defaultdict(list)
    for s in f['streams']:
        i = s['id']
        b = s['data']
        typ = s['type']
        if typ == 'VisualStates__ZLB':
            part, = s['parts']
            assert part['kind'] == 'opaque' and not part['covered']
            b = b''.join(zlib.decompress(b[a+8:z]) for a,z,_,_ in part['chunks'])
            assert hashlib.sha256(b).hexdigest() == part['digest']
        rows = list(keys(b))
        if typ in visual:
            spans, names = visual_rows(b, rows, typ)
            if names:
                assert not lookup
                lookup = names
                codes[int(f['version'])] += 1
        elif rows:
            assert typ in features
            matches[typ].extend(k for a,z,k in rows)
            spans = [[a, z, 'string'] for a,z,k in rows]
        else:
            continue
        if not spans:
            continue
        n = sum(z-a for a,z,k in spans)
        families[typ] += n
        sources[typ] += 1
        expanded = typ == 'VisualStates__ZLB'
        records.append([d, i, int(expanded), spans])
        if not expanded:
            assignments[i] = spans
    assert bool(lookup) == bool(matches[features[0]])
    lower = {name.lower() for name in lookup}
    for typ, names in matches.items():
        if names:
            stats[typ+'.files'] += 1
        for key in names:
            if key in lookup:
                result = 'exact'
            elif 'COPIED-'+key in lookup:
                result = 'prefixedOnly'
            elif key.lower() in lower:
                result = 'caseOnly'
            else:
                result = 'unmatched'
                failures[typ+'.'+d] += 1
            stats[typ+'.'+result] += 1
    for s in f['streams']:
        i = s['id']
        fresh = assignments.pop(i, [])
        j = 0
        left = []
        for a,z in prior.pop((d,i), []):
            pos = a
            while j < len(fresh) and fresh[j][0] < z:
                start,end,k = fresh[j]
                assert pos <= start < end <= z
                if start != pos:
                    left.append([pos, start])
                pos = end
                j += 1
            if pos < z:
                left.append([pos, z])
        assert j == len(fresh)
        if left:
            unused.append([d, i, left])
            open_bytes[s['type']] += sum(z-a for a,z in left)
    assert not assignments


def save(path, rows):
    body = json.dumps(rows, separators=(',', ':')).encode()
    path.write_bytes(gzip.compress(body, mtime=0))
    return hashlib.sha256(body).hexdigest()


if __name__ == '__main__':
    root, maps, ranges, remaining = map(Path, sys.argv[1:])
    p = HERE/'EXP176'
    baseline = json.loads((p/'counts.json').read_text())
    body = gzip.decompress((p/'gaps.json.gz').read_bytes())
    assert hashlib.sha256(body).hexdigest() == baseline['gapsSHA256']
    prior = {(d,i):r for d,i,r in json.loads(body)}
    for f in inputs(root, maps):
        scan(f, prior)
    assert not prior
    stats['innerOutside'] = baseline['summary']['innerOutside']-families[visual[1]]
    stats['streamOutside'] = sum(open_bytes.values())
    stats['streamGaps'] = sum(len(r) for d,i,r in unused)
    assert stats['streamOutside'] == baseline['summary']['outside']-sum(families.values())+families[visual[1]]
    print(json.dumps(dict(results=stats, bytes=families, streams=sources, negative=tests,
                          outside={k:open_bytes[k] for k in (visual[0], *features)},
                          unmatched=failures, nonemptyByCode=codes, rangesSHA256=save(ranges, records),
                          remainingSHA256=save(remaining, unused)), sort_keys=True, indent=2))
