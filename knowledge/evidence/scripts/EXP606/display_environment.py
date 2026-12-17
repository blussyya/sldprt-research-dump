"""EXP-606. Compare legacy display root bounds and environment copies."""
import argparse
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
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 200, 211, 340)]
from arrays import inputs
from definition import ENV, MGR, file_header_strings, font_table, image_transform
from expanded_face_arrays import expansion
from extend import checked
from manager import string

KINDS = {'DisplayLists__Zip', 'DisplayLists__ZLB'}
BAD = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)
BAR = 1e-9


def definition_positions(b, names):
    for m in re.finditer(re.escape(ENV), b):
        try:
            p, name = string(b, m.end())
        except BAD:
            continue
        if name and name.isprintable():
            yield p, name
            break
    else:
        return
    for c in re.finditer(b'\xff\xfe\xff', b[p:p+20000]):
        try:
            z, name = string(b, p+c.start())
        except BAD:
            continue
        if name and name in names:
            yield z, name


def prefix(x, y):
    lo, hi = 0, min(len(x), len(y))+1
    while hi-lo > 1:
        n = (lo+hi)//2
        if x[:n] == y[:n]:
            lo = n
        else:
            hi = n
    return lo


def face_ranges(path):
    result = defaultdict(list)
    if path:
        raw = gzip.decompress(path.read_bytes())
        source_counts = json.loads(path.with_name('counts.json').read_text())
        assert hashlib.sha256(raw).hexdigest() == source_counts['rangesSHA256']
        for d, i, j, _, _, _, _, fields in json.loads(raw):
            result[d, i, j].extend(p for p, q, label in fields if label == 'bounds' and q-p >= 80)
    return result


def bounds_match(b, p, lo, hi):
    mid = tuple((x+y)/2 for x, y in zip(lo, hi))
    reference = (*mid, *hi, *lo, math.dist(lo, hi)/2)
    values = struct.unpack_from('<10d', b, p)
    return all(abs(x-y) <= BAR for x, y in zip(values, reference))


def run(root, maps, reader, face_file, output):
    faces = face_ranges(face_file)
    rows = []
    c = Counter()
    lengths = defaultdict(Counter)
    labels = Counter()
    for f in inputs(root, maps):
        digest, code = f['sha'], f['version']
        streams = {s['type']: s for s in f['streams']}
        if 'Definition' not in streams:
            continue
        definition = streams['Definition']['data']
        names = set()
        try:
            names = file_header_strings(streams['Header2']['data'], code)[1]
        except BAD:
            pass
        positions = tuple(definition_positions(definition, names))
        try:
            (da, dx, dz), *_ = image_transform(definition, code, [])
        except (TypeError, *BAD):
            continue
        for s in f['streams']:
            if s['type'] not in KINDS:
                continue
            i = s['id']
            for j, part in enumerate(s['parts']):
                b = expansion(s, part, reader)
                c['sectionsChecked'] += 1
                matches = [a for a in (88, 96) if b.startswith(ENV, a)]
                if len(matches) != 1:
                    continue
                a, = matches
                c['literalRootEnvironment'] += 1
                try:
                    z, name = string(b, a+len(ENV))
                    q = b.index(MGR, z+17)
                except BAD:
                    c['rootWithoutNameOrManager'] += 1
                    continue
                if not name or not name.isprintable() or b[:8] != b'\x01\0\0\0'*2:
                    c['rootHeaderRejected'] += 1
                    continue
                candidates = [r for r, label in positions if label == name]
                if not candidates:
                    c['rootWithoutCheckedDefinitionName'] += 1
                    continue
                same = max(prefix(b[z:q], definition[r:r+q-z]) for r in candidates)
                p = z+17
                n = dz-da
                signature = definition[da-4:dz]
                if b[p-4:p+n] != signature or same < 17+n:
                    c['rootWithoutCheckedDefinitionTransform'] += 1
                    continue
                c['fontTableParsed'] += int(validate_fonts(b, q, code))
                c['startsAfter96Bytes'] += a == 96
                c['nameAlsoInHeader2'] += name in names
                c['fullCopyToFontManager'] += same == q-z
                c['shiftedTransformMatches'] += sum(
                    b[p-4+t:p+n+t] == signature for t in (-2, -1, 1, 2))
                c['sameWidthScaleOne'] += struct.unpack_from('<d', b, p+n-8)[0] == 1
                c['transformWithRotation'] += dx != da
                lengths['release'][code] += 1
                lengths['bodyToFontManagerBytes'][q-z] += 1
                lengths['exactCopyBytes'][same] += 1
                lengths['kind'][s['type']] += 1
                ranges = [[0, 8, 'rootWordsUnknown']]
                if pts := faces.get((digest, i, j)):
                    boxes = [struct.unpack_from('<10d', b, pt) for pt in pts]
                    lo = tuple(min(v[k+6] for v in boxes) for k in range(3))
                    hi = tuple(max(v[k+3] for v in boxes) for k in range(3))
                    c['sectionsWithFaceBounds'] += 1
                    if bounds_match(b, 8, lo, hi):
                        ranges += [[8,32,'boxCenter'], [32,56,'boxHigh'],
                                   [56,80,'boxLow'], [80,88,'boxHalfDiagonal']]
                        if a == 96:
                            ranges.append([88,96,'postBoundsWordUnknown'])
                            c['postBoundsWord1000'] += struct.unpack_from('<d', b, 88)[0] == 1000
                        c['boxMatchesFaceUnion1nm'] += 1
                        c['shiftedBoxMatches'] += sum(bounds_match(b, 8+t, lo, hi)
                                                      for t in (-2, -1, 1, 2))
                    else:
                        v = struct.unpack_from('<10d', b, 8)
                        root_lo, root_hi = v[6:9], v[3:6]
                        c['faceUnionMismatches'] += 1
                        c['mismatchesWithSelfConsistentRoot'] += (
                            all(x <= y for x,y in zip(root_lo,root_hi))
                            and bounds_match(b, 8, root_lo, root_hi))
                        c['mismatchesWithFaceUnionInsideRoot'] += (
                            all(x >= y-BAR for x,y in zip(lo,root_lo))
                            and all(x <= y+BAR for x,y in zip(hi,root_hi)))
                        c['mismatchesWithRootInsideFaceUnion'] += (
                            all(x >= y-BAR for x,y in zip(root_lo,lo))
                            and all(x <= y+BAR for x,y in zip(root_hi,hi)))
                        ranges.append([8,a,'rootBoundsUnknown'])
                else:
                    ranges.append([8,a,'rootBoundsUnknown'])
                ranges += [[a,a+len(ENV),'environmentDeclaration'],
                           [a+len(ENV),z,'environmentName'],
                           [z,p-4,'environmentPrefixUnknown'],
                           [p-4,p-1,'transformPrefixUnknown'],
                           [p-1,p,'rotationPresent']]
                if dx != da:
                    ranges.append([p,p+(dx-da),'rotation3x3'])
                ranges += [[p+dx-da,p+n-8,'translation3'], [p+n-8,p+n,'transformScale']]
                if p+n < z+same:
                    ranges.append([p+n,z+same,'exactCopyTailUnknown'])
                # Only the matching prefix is mapped when the two copies diverge.
                assert all(x[1] == y[0] for x, y in zip(ranges, ranges[1:]))
                c['verifiedRootEnvironments'] += 1
                for x,y,label in ranges:
                    labels[label] += y-x
                rows.append([digest, i, j, code, ranges])
    rows.sort(key=lambda row: row[:3])
    payload = (json.dumps(rows, separators=(',', ':'))+'\n').encode()
    if output:
        output.write_bytes(gzip.compress(payload, mtime=0))
    return dict(rangesSHA256=hashlib.sha256(payload).hexdigest(),
                checks=c, widths=lengths, rangeBytes=labels)


def validate_fonts(b, a, code):
    try:
        font_table(b, a, code, [])
        return True
    except BAD:
        return False


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for name in ('root', 'maps', 'reader'):
        ap.add_argument(name, type=Path)
    ap.add_argument('--faces', type=Path)
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    print(json.dumps(run(args.root, args.maps, args.reader, args.faces, args.out),
                     indent=2, sort_keys=True))
