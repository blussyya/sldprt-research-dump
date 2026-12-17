"""EXP-295. Read the counted pixel blocks of saved annotation views."""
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
from manager import string

MARK = bytes.fromhex('fffeff')
TEMPLATE = 'templatewidth='.encode('utf-16le')
IDS = 'IdsToShow='.encode('utf-16le')


def ends_at_ids(b, a):
    return b.startswith(MARK, a) and b.startswith(IDS, a + 4)


def main(root, maps, dest):
    result = []
    counts = defaultdict(Counter)
    sizes = Counter()
    for f in inputs(root, maps):
        code, sha = f['version'], f['sha']
        c = counts[code]
        c['parts'] += 1
        for s in f['streams']:
            b = s['data']
            if TEMPLATE not in b:
                continue
            for m in re.finditer(TEMPLATE, b):
                a = m.start() - 4
                if a < 0 or not b.startswith(MARK, a):
                    continue
                x, text = string(b, a)
                if not text.startswith('templatewidth=') or ',templateheight=' not in text:
                    continue
                c['templateStrings'] += 1
                if x + 16 > len(b):
                    continue
                width, height, stride, planes, bits = struct.unpack_from('<IIIHH', b, x)
                if not (0 < width <= 16384 and 0 < height <= 16384 and planes == 1
                        and bits == 32 and stride == 4 * width):
                    continue
                p = x + 16
                z = p + height * stride
                if z + 4 > len(b):
                    continue
                c['validHeaderAndLength'] += 1
                if not ends_at_ids(b, z):
                    continue
                q, ids = string(b, z)
                px = b[p:z]
                assert len(px) % 4 == 0
                values = len(set(struct.iter_unpack('<I', px)))
                c['bitmapEndsAtIds'] += 1
                c['pixelBytes'] += len(px)
                c['pixelCount'] += width * height
                c['fourthBytesAllZero'] += all(x == 0 for x in px[3::4])
                c['endMinusFourMatches'] += ends_at_ids(b, z - 4)
                c['endPlusFourMatches'] += ends_at_ids(b, z + 4)
                c['endPlusOneRowMatches'] += ends_at_ids(b, z + stride)
                c['endMinusOneRowMatches'] += ends_at_ids(b, z - stride)
                sizes[f'{width}x{height} stride {stride}'] += 1
                result.append([sha, s['id'], s['type'], code, a, x, p, z, q, width, height,
                               stride, values, len(ids.removeprefix('IdsToShow=').split())])
    combined = Counter()
    for c in counts.values():
        combined.update(c)
    raw = json.dumps(sorted(result), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=combined, byCode=counts, sizes=sizes,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
