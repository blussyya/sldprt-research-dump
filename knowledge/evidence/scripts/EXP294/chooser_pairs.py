"""EXP-294. Read paired face-chooser entries and compare their ordinal sets."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 191, 203)]
from arrays import arrays
from feature_nodes import inputs, xml
from manager import u32

SENTINELS = bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')
CHOOSER = bytes.fromhex('ffff01001600') + b'moPerBodyChooserData_c'
FACE = bytes.fromhex('ffff01000b00') + b'moFaceRef_c'
WIDTHS = {9000: 10, 11000: 14}


def word(b, a):
    return struct.unpack_from('<H', b, a)[0]


def rep(b, a):
    return struct.unpack_from('<HHHHIII', b, a)


def face(b, start, trailer, ids):
    literal = b.startswith(FACE, start)
    tag_end = start + (len(FACE) if literal else 2)
    p = tag_end + 38
    if p + 24 > len(b) or not (literal or 0x8000 <= word(b, start) < 0xffff):
        return
    if b[p - 18:p - 2] != SENTINELS or b[p - 2:p] != bytes(2):
        return
    if tuple(u32(b, tag_end + j) for j in (0, 4, 8)) != (1, 0, 6):
        return
    reps, same_class = [], None
    for _ in range(1024):
        if p + 20 > len(b):
            return
        tag, ctx, fr, ext, i, second, ordinal = rep(b, p)
        if tag == 0:
            break
        if not (0x8000 <= tag < 0xffff and ctx == 0 and 0x8000 <= fr < 0xffff
                and 0 < ext < 0x7fff and i in ids):
            return
        if not reps:
            if b[p + 20:p + 24] != bytes(4):
                return
            width = 24
        else:
            if (same_class is not None and tag != same_class) or tag == reps[0][2]:
                return
            if (fr, ext, i, second) != tuple(reps[0][3:7]):
                return
            same_class = tag
            width = 20
        reps.append([p, p + width, tag, fr, ext, i, second, ordinal])
        p += width
    else:
        return
    if not reps or b[p:p + trailer] != bytes(trailer):
        return
    return tag_end, p + trailer, reps


def main(root, maps, dest):
    counts = defaultdict(Counter)
    shape = Counter()
    mapped = []
    for f in inputs(root, maps):
        d, version = f['sha'], f['version']
        if version not in WIDTHS:
            continue
        ss = {s['type']: s for s in f['streams']}
        keys = ss.get('KeyWords', ss.get('KeyWords__ZLB'))
        ids = {int(x.get('id')) for x in xml(keys) if x.get('id') and x.get('Name')}
        c = counts[version]
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            a = b.find(CHOOSER)
            if a < 0:
                continue
            first = a + len(CHOOSER) + 2
            c['literalChoosers'] += 1
            if word(b, first - 2) != 2:
                continue
            c['countTwo'] += 1
            left = face(b, first, WIDTHS[version], ids)
            if left is None:
                continue
            second = left[1]
            right = face(b, second, WIDTHS[version], ids)
            if right is None:
                continue
            l, r = left[2], right[2]
            c['pairsFramed'] += 1
            c['entryBytes'] += right[1] - first
            c['firstOrdinalsZeroAndOne'] += (l[0][-1], r[0][-1]) == (0, 1)
            c['sameOwnerWords'] += l[0][3:7] == r[0][3:7]
            seen = [row[-1] for row in l[1:]]
            other = [row[-1] for row in r[1:]]
            c['sameOrdinalsInOrder'] += seen == other
            wanted = sorted(seen)
            c['sameOrdinalMultiset'] += wanted == sorted(other)
            shape[str(len(seen))] += 1
            for p in (first, second):
                c['shiftedStartMatches'] += sum(face(b, p + shift, WIDTHS[version], ids)
                                               is not None for shift in (-2, 2))
            for t, z, points, lines, arcs, declared in arrays(b, version):
                if z > a:
                    break
                numbers = sorted(u32(b, item[1] + 4) for item in lines + arcs)
                c['earlierSketches'] += 1
                c['earlierSketchIdMatches'] += numbers == wanted
            result = []
            for p, (q, z, reps) in ((first, left), (second, right)):
                result.append([p, q, z, [row[:6] + row[7:] for row in reps]])
            mapped.append([d, s['id'], version, a, result])
    combined = Counter()
    for c in counts.values():
        combined.update(c)
    raw = json.dumps(sorted(mapped), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=combined, byCode=counts, extraRowsPerEntry=shape,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
