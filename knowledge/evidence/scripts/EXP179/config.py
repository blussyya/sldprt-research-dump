"""EXP-179. Check the two lengths in Config-N and join the second block to ghost bodies."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE/'EXP170'))
from names import inputs

stats = Counter()
by_code = Counter()
topology = Counter()
offsets = []
outside = []
exceptions = []


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def second(b, n):
    pos = 18+n
    assert pos+4 <= len(b) and pos+4+u32(b, pos) == len(b)
    return pos+4


def atom(b, p, i, code, tags):
    if i == 0:
        assert b[p:p+14] == b'\xff\xff\x01\x00\x08\x00moAtom_c'
        p += 14
    else:
        tag = u16(b, p)
        assert 32768 < tag < 65535
        tags.add(tag)
        p += 2
    node = u16(b, p)
    p += 2
    if node:
        assert node in (32772, 32773) and b[p:p+3] == b'\xff\xfe\xff'
        end = p+4+b[p+3]*2
        b[p+4:end].decode('utf-16le')
        p = end
        stats['namedNodes'] += 1
    assert struct.unpack_from('<IIiI', b, p) == (1, 0x40000000, -1, 0)
    p += 16
    if code >= 10000:
        assert b[p:p+4] == b'\xff\xfe\xff\x00'
        p += 4
    if code >= 6000:
        assert u32(b, p) == 0
        p += 4
    words = struct.unpack_from('<15I', b, p)
    assert words[:2] == words[6:8] == (0, 0)
    assert words[10] == 0xffffffff and words[14] in (3, 6)
    return p+60, words[2]


def walk(b, start, code, spans, d, i):
    assert b[start:start+6] == bytes(6)
    ceiling, count = struct.unpack_from('<II', b, start+6)
    assert 0 <= count < len(b)//78
    p = start+14
    spans.append([start, p, 'atomHeader'])
    tags = set()
    ids = set()
    for x in range(count):
        end, ident = atom(b, p, x, code, tags)
        assert 101 <= ident <= ceiling and ident not in ids
        ids.add(ident)
        spans.append([p, end, 'atom', ident])
        p = end
    assert len(tags) <= 1
    stats['atomRows'] += count
    stats['belowCeiling'] += max(ids, default=101) < ceiling
    version, high, packed = struct.unpack_from('<III', b, p)
    if version > code:
        exceptions.append([d, i, code, version])
    stats['sameVersion'] += version == code
    n = packed & 0x0fffffff
    assert packed >> 28 == (2 if n else 1)
    assert n < len(b)//28
    spans.append([p, p+12, 'ghostHeader', version, high])
    p += 12
    slots = {}
    for _ in range(n):
        ident, kind, a, flag, present = struct.unpack_from('<IIIiI', b, p)
        assert 10000 < ident <= high and ident not in slots
        assert a in (0, 1) and flag == -1 and present == int(kind != 0)
        end = p+28+present*4
        assert b[end-8:end] == bytes(8)
        slots[ident] = kind
        spans.append([p, end, 'ghost', ident, kind])
        p = end
    stats['pastLast'] += high > max(slots, default=10000)
    assert b[p:p+16] == b'\xff\xff\x01\x00\x0a\x00moRelMgr_c'
    return slots


def compare(slots, rows):
    keys = [x[0] for x in rows]
    assert len(keys) == len(slots) and set(keys) == set(slots)
    assert not set(slots).intersection(x+1000000 for x in keys)
    assert not set(slots.values()).intersection(keys)
    stats['differentOrder'] += list(slots) != keys
    stats['multiple'] += len(rows) > 1
    stats['withGhost'] += bool(rows)
    stats['ghostRows'] += len(rows)
    for ident, body, attr, field, faces, edges, vertices, zero in rows:
        kind = slots[ident]
        if faces:
            shape = 'faces'
        elif edges:
            shape = 'edges'
        else:
            assert vertices == 1
            shape = 'origin' if zero else 'point'
        topology[str(kind)+'/'+shape] += 1


def scan(f, ghosts, prior):
    d = f['sha'][:8]
    code = int(f['version'])
    for s in f['streams']:
        i = s['id']
        fresh = []
        if s['type'] == 'Config-N':
            b = s['data']
            assert b[:14] == b'\xff\xff\x01\x00\x08\x00moPart_c'
            stats['config'] += 1
            fresh.append([0,14,'part'])
            if code in (1500, 1950):
                assert b[14:30] == b'\xff\xff\x01\x00\x0a\x00moHeader_c'
            else:
                n = u32(b, 14)
                start = second(b, n)
                by_code[code] += 1
                stats['framed'] += 1
                for shift in (-1, 1):
                    try:
                        second(b, n+shift)
                    except AssertionError:
                        stats['badLengthRejected'] += 1
                    else:
                        raise AssertionError('shifted split')
                fresh.extend([[14,18,'firstSize'], [start-4,start,'secondSize']])
                if code >= 4700:
                    slots = walk(b, start, code, fresh, d, i)
                    name = s['name'].split('/')[-1]+'-GhostPartition'
                    match = [s for s in f['streams'] if s['name'].split('/')[-1] == name]
                    assert len(match) == int(bool(slots))
                    rows = ghosts.pop((d, match[0]['id'])) if match else []
                    compare(slots, rows)
                    stats['walked'] += 1
            offsets.append([d, i, fresh])
        gaps = []
        j = 0
        for a,z in prior.pop((d,i), []):
            p = a
            while j < len(fresh) and fresh[j][0] < z:
                left, right = fresh[j][:2]
                assert p <= left < right <= z
                if p < left:
                    gaps.append([p, left])
                stats['addedBytes'] += right-left
                p = right
                j += 1
            if p < z:
                gaps.append([p, z])
        assert j == len(fresh)
        if gaps:
            outside.append([d,i,gaps])
            stats['streamOutside'] += sum(z-a for a,z in gaps)
            stats['gaps'] += len(gaps)


def save(path, rows):
    raw = json.dumps(rows, separators=(',', ':')).encode()
    path.write_bytes(gzip.compress(raw, mtime=0))
    return hashlib.sha256(raw).hexdigest()


if __name__ == '__main__':
    root, maps, bodies, ranges, remaining = map(Path, sys.argv[1:])
    ghosts = {(d,i):v for d,i,n,v in json.loads(bodies.read_text())}
    prev = HERE/'EXP177'
    last = json.loads((prev/'counts.json').read_text())
    raw = gzip.decompress((prev/'remaining.json.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == last['remainingSHA256']
    prior = {(d,i):spans for d,i,spans in json.loads(raw)}
    for f in inputs(root, maps):
        scan(f, ghosts, prior)
    assert not ghosts and not prior
    assert stats['streamOutside']+stats['addedBytes'] == last['results']['streamOutside']
    print(json.dumps(dict(results=stats, byCode=by_code, topology=topology, newer=exceptions,
                          rangesSHA256=save(ranges, offsets), remainingSHA256=save(remaining, outside)),
                     indent=2, sort_keys=True))
