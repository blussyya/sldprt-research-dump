"""EXP-181. Reconstruct every modern filler block from the gap lengths and one state."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

LABELS = ('Preview', 'PreviewPNG', 'Contents/DisplayLists', 'Contents/Definition',
          'Preview', 'PreviewPNG', 'swXmlContents/Features', 'swXmlContents/KeyWords',
          'Preview', 'PreviewPNG', 'Contents/Config-0-ResolvedFeatures',
          'Contents/Config-0-Partition', 'Preview', 'PreviewPNG', 'Contents/DisplayLists',
          'Contents/Config-0-ResolvedFeatures', 'Contents/Config-0-Partition', 'Preview')
NAMES = [bytes(((x << 4) & 255) | (x >> 4) for x in name.encode()) for name in LABELS]
MASK = (1 << 31) - 1
A = 214013
B = 2531011
INVERSE = pow(A, -1, MASK+1)
stats = Counter()
codes = Counter()
widths_by_key = {}
sizes = dict(local=set(), central=set(), end=set())


class Sequence:
    def __init__(self, state, reject=b''):
        self.state = state
        self.reject = reject
        self.skips = 0

    def draw(self):
        self.state = (self.state*A+B) & MASK
        return self.state >> 16

    def emit(self, n):
        assert 0 <= n < 128
        out = bytearray()
        while len(out) < n:
            x = self.draw() & 255
            if x in self.reject:
                self.skips += 1
            else:
                out.append(x)
        return bytes(out)


def candidates(first):
    # The first five bytes are always literal outputs, even at the smallest prefix.
    for low in range(65536):
        s = (first[0] << 16) | low
        if ((s*A+B) >> 16) & 255 != first[1]:
            continue
        if Sequence(s).emit(4) != first[1:]:
            continue
        for high in range(128):
            prefix = (high << 24) | s
            offset = (prefix-B)*INVERSE & MASK
            yield (offset-B)*INVERSE & MASK


def named(seq, width, stamp, ptr=None):
    n = seq.draw() % 10 + 5
    lead = seq.emit(n)
    name = NAMES[seq.draw() % len(NAMES)]
    size = n*width
    # The stamp occupies the ZIP time field. Its meaning is unknown.
    head = struct.pack('<HHH4sIIIHH', 20, 6, 8, stamp, size*2, size//2, size, len(name), 0)
    if ptr is not None:
        head = bytes(2)+head+bytes(10)+struct.pack('<I', ptr-8)
    rest = width-n-len(head)-len(name)
    return lead+head+name+seq.emit(rest), n, rest, name


def end(seq, width, central, count):
    n = seq.draw() % 10 + 5
    lead = seq.emit(n)
    head = struct.pack('<IHHIIH', 0, count, count, central, n*width*5, 0)
    rest = width-n-len(head)
    return lead+head+seq.emit(rest), n, rest


def dimensions(before, after):
    for w in range(42, 58):
        post, rem = divmod(after, w)
        if rem:
            continue
        for pre in range(1, 5):
            for count in range(3, 10):
                width, rem = divmod(before-pre*w, count)
                if not rem and 101 <= width <= 116:
                    yield width, count, w, pre, post


def measure(data, row):
    spans = row['spans']
    real = [a for a, z, k, *_ in spans if k == 'local']
    names = {data[a+30:a+30+struct.unpack_from('<H', data, a+26)[0]] for a in real}
    before, eo, k = spans[-3][:3]
    post = eo+22
    assert k == 'modernGap' and spans[-2][:3] == [eo, post, 'end']
    assert spans[-1][:3] == [post, len(data), 'modernGap']
    gaps = [(a, z) for a, z, k, *_ in spans if k == 'modernGap' and a < before]
    width = gaps[1][1]-gaps[1][0]
    assert 85 <= width <= 100 and gaps[0][0] == 8
    assert all(z-a == width for a, z in gaps[1:])
    assert (gaps[0][1]-8) % width == 0
    pointers = {p: data[p+10:p+14] for p in real}
    local = [(p, pointers[z]) for a, z in gaps for p in range(a, z, width)]
    assert len(local) > 4
    states = []
    for s in candidates(data[8:13]):
        seq = Sequence(s)
        if all(named(seq, width, stamp)[0] == data[p:p+width] for p, stamp in local[:4]):
            states.append(s)
    assert len(states) == 1
    shifted = Sequence((states[0]*A+B) & MASK)
    assert named(shifted, width, local[0][1])[0] != data[8:8+width]
    seq = Sequence(states[0])
    ranges = []
    previous = iter(real)
    prior = None
    next_ptr = next(previous)
    for i, (p, stamp) in enumerate(local):
        while next_ptr < p:
            prior, next_ptr = next_ptr, next(previous)
        chunk, n, rest, name = named(seq, width, stamp)
        assert chunk == data[p:p+width]
        stats['stateFitBytes' if i < 4 else 'otherLocalBytes'] += width
        stats['precedingStampMisses'] += prior is not None and pointers[prior] != stamp
        record(ranges, 'local', p, width, n, rest, name, names)
    # Use the common fields only to locate the end-shaped records before the true end.
    solutions = list(dimensions(eo-before, len(data)-post))
    stats['ambiguousLengths'] += len(solutions) > 1
    last = real[-1]
    tag = data[eo+4:eo+12]
    hits = data[before:eo].count(tag)

    def match(central, count, w, pre, after):
        if hits != pre:
            return False
        start = before+central*count
        marker = tag+struct.pack('<I', central)
        return all(marker in data[t+5:t+14+len(marker)] for t in range(start, eo, w))

    choice = [x for x in solutions if match(*x)]
    assert len(choice) == 1
    central, count, w, pre, after = choice[0]
    key = data[:4]
    stats['duplicateKeys'] += key in widths_by_key
    assert widths_by_key.setdefault(key, (width, central, w)) == (width, central, w)
    for i in range(count):
        p = before+i*central
        chunk, n, rest, name = named(seq, central, pointers[last], last)
        assert chunk == data[p:p+central]
        record(ranges, 'central', p, central, n, rest, name, names)
    assert seq.draw() % 4 + 1 == pre
    p = before+count*central
    unfiltered = None
    for i in range(pre+after):
        if i == pre:
            assert p == eo
            p = post
            seq.reject = data[eo:eo+4]
            unfiltered = Sequence(seq.state)
        chunk, n, rest = end(seq, w, central, len(real))
        assert chunk == data[p:p+w]
        if unfiltered:
            stats['unfilteredMisses'] += end(unfiltered, w, central, len(real))[0] != chunk
        stats['afterEnd' if i >= pre else 'beforeEnd'] += 1
        record(ranges, 'end', p, w, n, rest)
        p += w
    stats['discarded'] += seq.skips
    stats['filesWithDiscards'] += seq.skips != 0
    assert p == len(data)
    expected = sum(z-a for a, z, k, *_ in spans if k == 'modernGap')
    assert sum(z-a for a, z, *_ in ranges) == expected
    stats['physicalGapBytes'] += expected
    return ranges


def record(ranges, kind, p, width, n, rest, name=None, names=None):
    stats[kind+'Blocks'] += 1
    stats[kind+'Bytes'] += width
    stats[kind+'LiteralBytes'] += n+rest
    if name:
        stats[kind+'AbsentNames'] += name not in names
        stats[kind+'OddSizes'] += (width*n) % 2
    sizes[kind].add(width)
    ranges.append([p, p+width, kind, p+n-4, p+width-rest])


def main(root, maps, out):
    rows = {}
    for folder in ['new', 'online', 'original']:
        for path in sorted((root/('test files '+folder)).rglob('*')):
            if path.suffix.lower() != '.sldprt' or 'not-a-part' in path.parts:
                continue
            data = path.read_bytes()
            ident = hashlib.sha256(data).hexdigest()
            row = json.loads(gzip.decompress((maps/(ident+'.json.gz')).read_bytes()))
            assert row['sha'] == ident and row['size'] == len(data)
            if row['container'] != 'modern':
                continue
            assert ident not in rows
            codes[row['version']] += 1
            rows[ident] = measure(data, row)
    assert len(rows) == 178
    raw = (json.dumps(rows, sort_keys=True, separators=(',', ':'))+'\n').encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    result = dict(stats=stats, byCode=codes, widths={k: sorted(v) for k, v in sizes.items()},
                  rangesSHA256=hashlib.sha256(raw).hexdigest())
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
