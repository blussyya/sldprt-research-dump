"""EXP-302. Check the component width inside declared face wrappers."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203)]
from feature_nodes import inputs
from manager import u32

WRAPPER = bytes.fromhex('ffff01000c00') + b'moCompFace_c'
FACE = bytes.fromhex('ffff01000b00') + b'moFaceRef_c'
SENTINELS = bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')


def width(code):
    if code == 4400:
        return 39
    if code <= 10000:
        return 43
    if code == 11000:
        return 67
    if code == 12000:
        return 75
    if code <= 16000:
        return 79
    return 83


def at(b, a):
    if b.startswith(FACE, a):
        return a + len(FACE), 'literal'
    if a + 2 > len(b):
        return a, None
    tag = struct.unpack_from('<H', b, a)[0]
    return a + 2, 'short' if 0x8000 <= tag < 0xffff else None


def has_face_prefix(b, a):
    p, kind = at(b, a)
    return (kind is not None and p + 38 <= len(b) and u32(b, p) == 1
            and u32(b, p + 4) == 0 and b[p + 20:p + 36] == SENTINELS
            and b[p + 36:p + 38] == bytes(2))


def main(root, maps, dest):
    by = defaultdict(Counter)
    kinds = Counter()
    rejected = []
    records = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        for s in f['streams']:
            family = s['type']
            if family not in ('Config-N', 'Config-N-ResolvedFeatures'):
                continue
            b = s['data']
            c = by[(family, code)]
            for m in re.finditer(WRAPPER, b):
                a = m.end()
                start = a + 2
                z = start + width(code)
                c['wrappers'] += 1
                if z + 3 > len(b):
                    continue
                comp_tag = struct.unpack_from('<H', b, a)[0]
                if (comp_tag < 0x8000 or comp_tag == 0xffff
                        or b[start:start + 2] != bytes.fromhex('0200') or b[z] != 0
                        or not has_face_prefix(b, z + 1)):
                    rejected.append([d[:8], s['id'], code, m.start(), z + 1])
                    continue
                p, kind = at(b, z + 1)
                value = u32(b, p + 8)
                c[kind + 'Accepted'] += 1
                c['checkedBytes'] += p + 38 - m.start()
                c['shorterByTwoAccepted'] += has_face_prefix(b, z - 1)
                c['longerByTwoAccepted'] += has_face_prefix(b, z + 3)
                kinds[value] += 1
                records.append([d, s['id'], code, m.start(), a, start, z, p, p + 38,
                                kind, value])
    total = Counter()
    for c in by.values():
        total.update(c)
    raw = json.dumps(sorted(records), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byStreamAndCode=[[k, c] for k, c in sorted(by.items()) if c],
                          faceKindWords=kinds, rejected=sorted(rejected),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
