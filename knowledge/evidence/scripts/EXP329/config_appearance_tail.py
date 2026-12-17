"""EXP-329. Read the configuration appearance tail to the units declaration."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 317)]
from feature_nodes import inputs
from component_appearance import wide

NAME = b'moUnitsTable_c'
UNITS = struct.pack('<3H', 0xffff, 1, len(NAME)) + NAME
OLDER_FOOTER = {6000: 12, 7000: 12, 8000: 12, 9000: 12,
                10000: 16, 11000: 20, 12000: 20, 13000: 20}


def parse(b, start, code, limit):
    strings = []

    def read(a):
        s = wide(b, a, limit)
        if s is None:
            raise ValueError('string')
        z, name = s
        strings.append([a, z, len(name)])
        return z

    try:
        if code in OLDER_FOOTER:
            p = read(start + 8) + 8
            p = read(p) + OLDER_FOOTER[code]
        elif 14000 <= code <= 18000:
            p = start + 4
            for _ in range(3):
                p = read(p)
            p += 92
            p = read(p) + (4 if code == 14000 else 8)
            p = read(p) + 8
            p = read(p) + (20 if code < 17000 else 24)
        elif code == 19000:
            p = start + 4
            p = read(p) + 8
            p = read(p) + 8
            p = read(p) + 216
            for _ in range(4):
                p = read(p)
            p = read(p) + 4
            p = read(p)
            p = read(p) + 28
            p = read(p)
            p = read(p) + 8
            for _ in range(3):
                p = read(p)
        else:
            return None
    except ValueError:
        return None
    return p, strings


def main(root, maps, appearances, dest):
    starts = {(d, i): offsets[-1]
              for d, i, _, _, _, _, _, _, offsets, _, declaration
              in json.loads(gzip.decompress(appearances.read_bytes())) if declaration}
    counts = defaultdict(Counter)
    widths = Counter()
    rows, rejects = [], []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        for s in f['streams']:
            if s['type'] != 'Config-N' or (d, s['id']) not in starts:
                continue
            b = s['data']
            a = starts[d, s['id']]
            n = b.find(UNITS, a)
            if n < 0 or n - a > 1500:
                c['noBoundedUnits'] += 1
                continue
            c['considered'] += 1
            parsed = parse(b, a, code, min(a + 1500, len(b)))
            if parsed is None or parsed[0] != n:
                rejects.append([d[:8], s['id'], code, a, n])
                continue
            end, strings = parsed
            c['unitsBoundaryMatches'] += 1
            c['bytes'] += end - a
            c['strings'] += len(strings)
            c['nonemptyStrings'] += sum(length > 0 for _, _, length in strings)
            for shift in (-2, 2):
                v = parse(b, a + shift, code, min(a + 1500, len(b)))
                c['shiftedUnitsBoundaryMatches'] += v is not None and v[0] == n
            widths[(code, end - a)] += 1
            rows.append([d, s['id'], code, a, end, strings])
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, widths=sorted(widths.items()),
                          rejected=sorted(rejects), rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
