"""EXP-336. Check fields and boundaries after displayed-dimension favourites."""
import gzip
import hashlib
import json
import re
import struct
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / 'EXP203')]
from feature_nodes import inputs

IDENTITY = struct.pack('<9d', 1, 0, 0, 0, 1, 0, 0, 0, 1)
WIDE_EMPTY = bytes.fromhex('fffeff00')
FIXED = {
    7000: 368, 8000: 368, 9000: 416, 10000: 420, 11000: 424, 12000: 424,
    13000: 424, 14000: 424, 15000: 428, 16000: 428, 17000: 428, 18000: 428,
    19000: 428,
}
DECLARATION = re.compile(bytes.fromhex('ffff0100'))


def load(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def literal_class(b, a, z):
    for m in DECLARATION.finditer(b, a, z):
        p = m.start()
        if p + 6 > z:
            continue
        n = struct.unpack_from('<H', b, p + 4)[0]
        if not 0 < n < 100 or p + 6 + n > z:
            continue
        if re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]*', b[p + 6:p + 6 + n]):
            return True
    return False


def main(root, maps, first, more, favourites, reverse, dest):
    starts = defaultdict(set)
    tails = defaultdict(set)
    for arg in (first, more, reverse):
        for row in load(arg):
            d, i, _, a = row[:4]
            starts[d, i].add(a)
            if arg == reverse:
                tails[d, i].add(row[-2])
    for row in load(favourites):
        d, i = row[:2]
        tails[d, i].add(row[6])
    by_code = defaultdict(Counter)
    observed_widths = Counter()
    rows = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        if code not in FIXED:
            continue
        c = by_code[code]
        for s in f['streams']:
            key = d, s['id']
            if key not in tails:
                continue
            b = s['data']
            locations = sorted(starts[key])
            for a in sorted(tails[key]):
                c['favouriteTails'] += 1
                expected = a + FIXED[code]
                if b[a + 70:a + 142] != IDENTITY:
                    continue
                offsets = [198, 202, 206, 210, 306, 310]
                if code >= 9000:
                    offsets.append(326)
                if code >= 11000:
                    offsets.append(370)
                if any(b[a + p:a + p + 4] != WIDE_EMPTY for p in offsets):
                    continue
                c['commonFields'] += 1
                c['emptyStrings'] += len(offsets)
                c['negativeOneF64'] += b[a + 4:a + 12] == struct.pack('<d', -1)
                c['alternateF64'] += b[a + 4:a + 12] == bytes.fromhex('8bc22e8a1ef8583f')
                c['identityShifted'] += sum(b[a + 70 + dx:a + 142 + dx] == IDENTITY
                                            for dx in (-2, 2))
                i = bisect_right(locations, a)
                end = None
                if i < len(locations):
                    z = locations[i]
                    if 300 <= z - a <= 1200:
                        c['nextCheckedDimensionWithin1200'] += 1
                        observed_widths[code, z - a] += 1
                    if z == expected and not literal_class(b, a, z):
                        end = z
                        c['fixedWidthBeforeNextDimension'] += 1
                        c['fixedWidthBytes'] += z - a
                    c['shiftedNextDimension'] += z in (expected - 2, expected + 2)
                rows.append([d, s['id'], code, a, end, offsets])
    total = Counter()
    for c in by_code.values():
        total.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=by_code,
                          observedWidths=[[*k, n] for k, n in sorted(observed_widths.items())],
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
