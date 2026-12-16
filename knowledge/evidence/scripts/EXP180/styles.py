"""EXP-180. Locate font settings in Config-N and check the records beside them."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE/'EXP170'))
from names import inputs

stats = Counter()
by_code = Counter()
by_layout = Counter()
adjacent = Counter()
font_values = Counter()
line_values = Counter()
tick = b'\xff\xfe\xff'
suffix = struct.pack('<4d', 1, 0, 0, 1)
line_end = bytes.fromhex('00 00 00 00 80 bf 00 00')
ranges = []
outside = []


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def head(b, p):
    # These labels use the short form of the MFC string length.
    if b[p:p+3] != tick or p+4 > len(b) or not 0 < b[p+3] < 255:
        return None
    z = p+4+b[p+3]*2
    if z > len(b):
        return None
    try:
        label = b[p+4:z].decode('utf-16le')
    except UnicodeDecodeError:
        return None
    if label.isprintable():
        return z


def font(b, p, stop):
    z = head(b, p)
    if not z or z+64 > stop or b[z+32:z+64] != suffix:
        return None
    size, = struct.unpack_from('<d', b, z)
    if size == -1 or 1e-7 <= size <= 1:
        return z


def units(b, p, width, refs, spans):
    # Numbers are little-endian. EXP-081 gives the length of the inline units.
    angle = p-width
    second = angle-width-2
    assert u16(b, angle-2) == 0
    tag = u16(b, second-2)
    if tag:
        assert 32768 < tag < 65535
        refs.add(tag)
        spans.append([second-width-2, second-2, 'unit'])
        spans.append([second-2, second, 'unitTag'])
        stats['threeUnits'] += 1
    else:
        stats['twoUnits'] += 1
    spans.extend([[second, angle-2, 'unit'], [angle-2, angle, 'null'], [angle, p, 'unit']])
    for a,z,k in spans[-(5 if tag else 3):]:
        if k != 'unit':
            continue
        code, flag, step, digits, word, value = struct.unpack_from('<IIdIId', b, a)
        assert 1 <= code <= 8 and flag in (0,1) and math.isfinite(step) and 0 < step < 1000
        assert value == 0.78539816339745 and z-a == width
        stats['unitSlots'] += 1
        stats['flagZero'] += not flag


def lines(b, pos, count, spans):
    for _ in range(count):
        end = head(b, pos)
        assert end and b[end:end+8] == line_end
        label = b[pos+4:end].decode('utf-16le')
        assert label in ('CONTINUOUS', 'Visible')
        line_values[label] += 1
        spans.append([pos, end+8, 'line'])
        pos = end+8


def style(s, code, anchor):
    b = s['data']
    assert b[anchor:anchor+16] == b'\xff\xff\x01\x00\x0a\x00moRelMgr_c'
    stop = b.index(b'\xff\xff\x01\x00\x0d\x00moEnvFolder_c', anchor+16)
    refs = set()
    spans = [[anchor, anchor+16, 'moRelMgr_c']]
    width = 50 if code < 8000 else 64
    declaration = b.index(b'moLengthUserUnits_c')+len(b'moLengthUserUnits_c')
    dual = u16(b, declaration+width)
    assert declaration+width < anchor
    labels = set()
    seq = []
    for match in re.finditer(tick, b[anchor+16:stop]):
        p = anchor+16+match.start()
        z = font(b, p, stop)
        if z is None:
            continue
        labels.add(b[p+4:z])
        height, a, x, y, c, dist = struct.unpack_from('<d4Id', b, z)
        assert x == y == 0 and a in (0,10,12,14,24) and c in (0,2)
        assert dist in (0, 0.001, 0.0015)
        font_values[str(height)] += 1
        extra = code >= 17000
        assert (b[z+64:z+68] == struct.pack('<I', 400)) == extra
        end = z + (68 if extra else 64)
        if seq and p == seq[-1][2]:
            adjacent[code] += 1
        seq.append((p,z,end))
        stats['extraWord'] += extra
        for shift in (-2, 2):
            stats['shiftMatches'] += b[z+32+shift:z+64+shift] == suffix
    # Test the numeric pattern on its own, with no string anchor.
    hits = {m.start() for m in re.compile(b'(?='+re.escape(suffix)+b')').finditer(b,anchor+16,stop)}
    observed = {z+32 for p,z,end in seq}
    assert observed <= hits
    stats['suffixOnly'] += len(hits-observed)
    stats['archivesWithOtherSuffixes'] += bool(hits-observed)
    by_code[code] += 1
    by_layout[str(code)+'/'+str(len(seq))] += 1
    stats['fonts'] += len(seq)
    stats['archives'] += 1
    for i,(p,z,end) in enumerate(seq):
        pair = 1 <= i <= (9 if code == 4700 else 10)
        if pair:
            units(b, p, width, refs, spans)
        spans.append([p,z,'fontName'])
        spans.append([z,end,'fontData'])
        if pair:
            lines(b, end, 1 if code < 7000 else 2, spans)
    assert len(refs) <= 1
    if dual:
        assert refs == {dual}
        stats['confirmedTag'] += 1
    elif refs:
        stats['localTag'] += 1
    else:
        stats['noTag'] += 1
    assert spans[-1][1] <= stop
    for left, right in zip(spans, spans[1:]):
        assert left[1] <= right[0]
    return spans, labels


def unpack(p, name):
    raw = gzip.decompress((p/(name+'.json.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest() == json.loads((p/'counts.json').read_text())[name+'SHA256']
    return json.loads(raw)


def save(path, rows):
    body = json.dumps(rows, separators=(',', ':')).encode()
    path.write_bytes(gzip.compress(body, mtime=0))
    return hashlib.sha256(body).hexdigest()


root, maps, result, remaining = map(Path, sys.argv[1:])
base = HERE/'EXP179'
prior = {(d,i):g for d,i,g in unpack(base, 'remaining')}
anchors = {(d,i):r[-1][1] for d,i,r in unpack(base, 'ranges') if len(r)>3}
labels = set()
for f in inputs(root, maps):
    d, code = f['sha'][:8], int(f['version'])
    for s in f['streams']:
        i = s['id']
        spans = []
        if (d,i) in anchors:
            spans, seen = style(s, code, anchors.pop((d,i)))
            labels.update(seen)
            ranges.append([d,i,spans])
        gaps = []
        j = 0
        for a,z in prior.pop((d,i), []):
            p = a
            while j < len(spans) and spans[j][0] < z:
                start, end, label = spans[j]
                assert p <= start < end <= z
                if p < start:
                    gaps.append([p, start])
                stats['bytes.'+label] += end-start
                p = end
                j += 1
            if p < z:
                gaps.append([p, z])
        assert j == len(spans)
        if gaps:
            outside.append([d,i,gaps])
            stats['streamOutside'] += sum(z-a for a,z in gaps)
            stats['gaps'] += len(gaps)
assert not prior and not anchors
stats['distinctNames'] = len(labels)
stats['addedBytes'] = sum(v for k,v in stats.items() if k.startswith('bytes.'))
assert stats['addedBytes']+stats['streamOutside'] == json.loads((base/'counts.json').read_text())['results']['streamOutside']
print(json.dumps(dict(results=stats, byCode=by_code, byLayout=by_layout, adjacent=adjacent,
                      height=font_values, lines=line_values, rangesSHA256=save(result,ranges),
                      remainingSHA256=save(remaining,outside)), sort_keys=True, indent=2))
