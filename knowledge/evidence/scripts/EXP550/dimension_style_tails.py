"""EXP-550. Read the settings fields immediately before dimension units."""
import hashlib
import json
import lzma
import re
import sys
from collections import Counter
from pathlib import Path
from struct import Struct

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP170'))
from names import inputs

MARK = re.compile(b'\xff\xfe\xff')
REL = b'\xff\xff\x01\x00\x0a\x00moRelMgr_c'
ENV = b'\xff\xff\x01\x00\x0d\x00moEnvFolder_c'
I = Struct('<I')
H = Struct('<H')
D = Struct('<d')
PAIR = Struct('<2dI')
UNIT = Struct('<IIdIId')
BASIS = Struct('<4d').pack(1, 0, 0, 1)
LINE = bytes.fromhex('0000000080bf0000')


def u16(b, p):
    return H.unpack_from(b, p)[0]


def u32(b, p):
    return I.unpack_from(b, p)[0]


def string(b, p, end):
    if p+4 > end or b[p:p+3] != MARK.pattern or b[p+3] == 255:
        return
    stop = p+4+2*b[p+3]
    if stop > end:
        return
    try:
        s = b[p+4:stop].decode('utf-16le')
    except UnicodeDecodeError:
        return
    if not s or s.isprintable():
        return stop, s


def fonts(b, a, z, width):
    for hit in MARK.finditer(b, a, z):
        p = hit.start()
        label = string(b, p, z)
        if not label or not label[1]:
            continue
        e = label[0]
        if e+width > z or b[e+32:e+64] != BASIS:
            continue
        height, = D.unpack_from(b, e)
        if height == -1 or 1e-7 <= height <= 1:
            yield p, e+width


def units_start(b, p, width):
    # EXP-180 bounds the inline records independently of the settings tail.
    if p < 2*width+4:
        return

    def checked(a):
        unit, flag, step, digits, word, angle = UNIT.unpack_from(b, a)
        return 1 <= unit <= 8 and flag in (0, 1) and 0 < step < 1000 and angle == .78539816339745

    last = p-width
    first = last-width-2
    if u16(b, last-2) or not checked(last) or not checked(first):
        return
    older = first-width-2
    if older >= 0 and 0x8000 < u16(b, first-2) < 0xffff and checked(older):
        return older
    return first


def lines_end(b, p, z, code):
    for _ in range(1 if code < 7000 else 2):
        item = string(b, p, z)
        if not item:
            return
        end, name = item
        if name not in ('CONTINUOUS', 'Visible') or b[end:end+8] != LINE:
            return
        p = end+8
    return p


def read(b, code, counts, versions, widths):
    a = b.find(REL)
    z = b.find(ENV, a+len(REL))
    if a < 0 or z < 0:
        return
    labels = list(fonts(b, a+len(REL), z, 68 if code >= 17000 else 64))
    expected = 9 if code == 4700 else 10
    counts['styleArchives'] += 1
    for j, (_, p) in enumerate(labels[:expected]):
        if j+1 >= len(labels):
            break
        next_font = labels[j+1][0]
        q = units_start(b, next_font, 50 if code < 8000 else 64)
        if q is None or q <= p:
            continue
        if j:
            p = lines_end(b, p, q, code)
            if p is None:
                continue
        counts['candidateIntervals'] += 1
        found = []
        for hit in MARK.finditer(b, p, q):
            x = hit.start()
            if x < p+44 or q-x < 70:
                continue
            left = string(b, x, q)
            if left is None:
                continue
            y, name1 = left
            right = string(b, y, q)
            if right is None:
                continue
            u, name2 = right
            if q-u != 62 or u16(b, u+48) != 0xffff or u16(b,q-2):
                continue
            one = PAIR.unpack_from(b, x-44)
            two = PAIR.unpack_from(b, x-24)
            if any(not (v == 0 or 1e-9 <= v <= 1000) for v in one[:2]+two[:2]):
                continue
            found.append((x,y,u,one,two,bool(name1),bool(name2)))
        if len(found) != 1:
            counts['notUnique'] += 1
            continue
        x,y,u,one,two,n1,n2 = found[0]
        counts['frames'] += 1
        counts['twoEmptyStrings'] += not n1 and not n2
        counts['firstF64Equal'] += one[0] == two[0]
        counts['secondF64Equal'] += one[1] == two[1]
        counts['rowWordsEqual'] += one[2] == two[2]
        counts['pairF64BitsEqual'] += b[x-44:x-28] == b[x-24:x-8]
        counts['fourLeadingU32Zero'] += b[u:u+16] == bytes(16)
        counts['firstNonDefaultSecondDefault'] += one[0] != 1 and two[0] == 1
        counts['firstValueNonDefault'] += one[0] != 1
        counts['secondValueNonDefault'] += two[0] != 1
        for delta in (-4, -2, 2, 4):
            counts['matchAtShift'+str(delta)] += b[x-44:x-28] == b[x-24+delta:x-8+delta]
        versions[code] += 1
        widths[q-p] += 1
        labels_out = [
            (x-44,x-36,'firstF64Unknown'), (x-36,x-28,'secondF64Unknown'),
            (x-28,x-24,'rowWordUnknown'), (x-24,x-16,'firstF64Unknown'),
            (x-16,x-8,'secondF64Unknown'), (x-8,x-4,'rowWordUnknown'),
            (x-4,x,'betweenWordUnknown'), (x,y,'tailCString'), (y,u,'tailCString'),
            (u,u+16,'tailValuesUnknown'), (u+16,u+32,'tailWordGroupUnknown'),
            (u+32,u+48,'tailSmallWordGroupUnknown'), (u+48,u+50,'minusOneSentinel'),
            (u+50,q-2,'terminalFieldsUnknown'), (q-2,q,'terminalZeroU16'),
        ]
        assert all(a < z for a,z,_ in labels_out)
        yield labels_out


def main():
    root, maps, target = map(Path, sys.argv[1:])
    counts, versions, widths = Counter(), Counter(), Counter()
    rows = []
    for f in inputs(root, maps):
        code = int(f['version'])
        for s in f['streams']:
            if s['type'] != 'Config-N':
                continue
            for spans in read(s['data'], code, counts, versions, widths):
                rows.append([f['sha'][:8], s['id'], spans])
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=versions, intervalWidths=widths,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
