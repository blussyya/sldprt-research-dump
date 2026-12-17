"""EXP-183. Read point lists and test their handle numbers against line and arc slots."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP170'))
from names import inputs

MARK = bytes.fromhex('ff ff ff ff ff ff ff ff 00 00 80 bf')
ONE = re.compile(re.escape(struct.pack('<d', 1)))
MINUS = bytes.fromhex('fe ff ff ff')
CLASS = b'\xff\xff\x01\x00\x08\x00sgSketch'
counts = Counter()
by_code = defaultdict(Counter)
exceptions = defaultdict(Counter)
spans = []
residual = []
seen = set()


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def candidates(b, mark, stop, code):
    # The external object is variable in length. Record its extent but leave its fields open.
    ref = u16(b, mark+35)
    first = mark+48
    for hit in ONE.finditer(b, first, stop):
        if not ref and hit.start() != first:
            break
        data = hit.end()
        if code >= 11000:
            if b[data:data+8] != bytes(8):
                continue
            data += 8
        if struct.unpack_from('<d', b, data+8)[0] == -1:
            yield ['s', mark-8, data+20, data, hit.start()-11, []]
            continue
        p = data+22
        handles = []
        for _ in range(2):
            tag = u16(b, p)
            p += 2
            if tag == 65535:
                size = u16(b, p+2)
                if size > 100:
                    break
                p += 4+size
            if tag >= 0x8000:
                handles.append(u16(b, p))
                p += 10 if code >= 7000 else 6
        else:
            if b[p+2:p+6] == MINUS:
                yield ['p', mark-10, p+42, data, hit.start()-11, handles]


def arrays(b, code):
    # EXP-079 gives the point and segment layouts. Test only complete counted runs.
    marks = [m.start()-5 for m in re.finditer(MARK, b)
             if b[m.start()+26:m.start()+30] == MARK[-4:]]
    counts['marks'] += len(marks)
    opts = defaultdict(list)
    for mark, stop in zip(marks, marks[1:]+[len(b)-148]):
        for row in candidates(b, mark, stop, code):
            opts[row[1]].append(row)
    tags = set()
    previous = 0
    for start in sorted(opts):
        a = start-4
        declared = b[a-len(CLASS):a] == CLASS
        if not declared and u16(b, a-2) < 0x8000:
            continue
        count = u16(b, a)
        if not 1 <= count <= len(opts):
            continue
        p = start
        points, lines, arcs = [], [], []
        for _ in range(count):
            rows = [r for r in opts.get(p, []) if r[0] == 'p' and u16(b, r[3]) < 50]
            if len(rows) != 1:
                break
            points.append(rows[0])
            p = rows[0][2]
        if len(points) != count:
            continue
        for group in (lines, arcs):
            size = u16(b, p)
            p += 6
            for _ in range(size):
                rows = [r for r in opts.get(p, []) if r[0] == 's']
                if len(rows) != 1:
                    break
                group.append(rows[0])
                p = rows[0][2] + (20 if group is arcs else 0)
            if len(group) != size:
                break
            if group is lines:
                bridge = b[p:p+6]
                p += 6
        else:
            assert a >= previous and p+30 <= len(b)
            assert not u16(b, a+2) and bridge == bytes(6)
            if not declared:
                tags.add(u16(b, a-2))
            previous = p
            yield a, p, points, lines, arcs, declared
    assert len(tags) <= 1


def check(b, code, d, key, item):
    a, z, points, lines, arcs, declared = item
    size = len(points)
    extra = b[z:z+30] != bytes(30)
    group = 'more' if extra else 'zero'
    seen.add(d)
    for stats in (counts, by_code[code]):
        stats['arrays'] += 1
        stats['bytes'] += z-a
        stats['points'] += size
        stats['lines'] += len(lines)
        stats['arcs'] += len(arcs)
        stats['declaration'] += declared
    counts[group+'Arrays'] += 1
    xy = [struct.unpack_from('<dd', b, r[3]+2) for r in points]
    assert all(math.isfinite(x) and math.isfinite(y) for x, y in xy)
    slots = defaultdict(set)
    ids = defaultdict(set)
    for entities in (lines, arcs):
        for pos, (_, start, end, data, _, _) in enumerate(entities):
            left, right = struct.unpack_from('<HH', b, data)
            ident = u32(b, start+4)
            for index in (left, right):
                slots[index].add(pos)
                ids[index].add(ident)
            high = max(left, right)
            if entities is arcs:
                centre = u16(b, end)
                assert b[end+2:end+18] == MINUS*4
                high = max(high, centre)
            if high >= size:
                counts['badLines' if entities is lines else 'badArcs'] += 1
                exceptions[key]['indices'] += 1
            elif entities is arcs and left != right:
                radius = math.dist(xy[left], xy[centre])
                other = math.dist(xy[right], xy[centre])
                counts['nonclosedArcs'] += 1
                if abs(radius-other) <= 1e-9:
                    counts['equalRadii'] += 1
                else:
                    exceptions[key]['radii'] += 1
    for i, row in enumerate(points):
        for handle in row[-1]:
            counts[group+'Handles'] += 1
            if handle not in slots[i]:
                counts[group+'Misses'] += 1
                exceptions[key]['handles'] += 1
            if not extra:
                counts['idHits'] += handle in ids[i]
                counts['oneBasedIDHits'] += handle+1 in ids[i]
                counts['shiftedSlotHits'] += handle+1 in slots[i]
    fields = []
    for kind, start, end, data, tail, _ in points+lines+arcs:
        ptr = start + (45 if kind == 'p' else 43)
        assert ptr+2 <= tail
        if u16(b, ptr):
            counts['opaqueReferences'] += 1
            counts['opaqueBytes'] += tail-ptr
        else:
            assert tail == ptr+2
        fields.append([start, tail, data])
    return [a, z, size, len(lines), len(arcs), fields]


def save(path, obj):
    raw = json.dumps(obj, separators=(',', ':')).encode()
    path.write_bytes(gzip.compress(raw, mtime=0))
    return hashlib.sha256(raw).hexdigest()


def main(root, maps, dest, gaps):
    old = gzip.decompress((BASE/'EXP180/remaining.json.gz').read_bytes())
    ref = json.loads((BASE/'EXP180/counts.json').read_text())
    assert hashlib.sha256(old).hexdigest() == ref['remainingSHA256']
    opened = {(d, i): rows for d, i, rows in json.loads(old)}
    added = {}
    for f in inputs(root, maps):
        d = f['sha'][:8]
        for stream in f['streams']:
            if stream['type'] != 'Config-N-ResolvedFeatures':
                continue
            counts['streamsTested'] += 1
            i, b, code = stream['id'], stream['data'], f['version']
            items = [check(b, code, d, f'{d}:{i}:{r[0]}', r) for r in arrays(b, code)]
            if items:
                spans.append([d, i, items])
                added[d, i] = [(a, z) for a, z, *_ in items]
    for (d, i), ranges in sorted(opened.items()):
        use = iter(added.pop((d, i), []))
        next_span = next(use, None)
        remaining = []
        for a, z in ranges:
            while next_span and next_span[0] < z:
                start, stop = next_span
                assert a <= start < stop <= z
                if start > a:
                    remaining.append([a, start])
                a = stop
                next_span = next(use, None)
            if a < z:
                remaining.append([a, z])
        assert not next_span
        if remaining:
            residual.append([d, i, remaining])
            counts['outside'] += sum(z-a for a, z in remaining)
    assert not added and counts['outside']+counts['bytes'] == ref['results']['streamOutside']
    counts['zeroMisses'] += 0
    counts['streamsMatched'] = len(spans)
    counts['filesMatched'] = len(seen)
    result = dict(stats=counts, byCode=by_code, exceptions=exceptions,
                  rangesSHA256=save(dest, spans), remainingSHA256=save(gaps, residual))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
