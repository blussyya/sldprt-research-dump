"""EXP-305. Locate favourite handles after display-dimension strings."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP271'))
from display_handle_repeats import D, H, WIDTH, bounds, inputs, strings, u16

NAME = bytes.fromhex('ffff01001200') + b'moFavoriteHandle_c'
WORDS = struct.pack('<Ii', 0, -1)


def main(root, maps, first, second, output):
    old = defaultdict(list)
    for path in (first, second):
        for row in json.loads(gzip.decompress(path.read_bytes())):
            old[row[0], row[1]].append(row)
    by = defaultdict(Counter)
    result = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        if code not in WIDTH:
            continue
        c = by[code]
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            i, b = s['id'], s['data']
            prior = old.get((d, i), [])
            known = set()
            for m in re.finditer(re.escape(D), b):
                marked = bounds(b, m.end(), code)
                if not marked or not b.startswith(H, marked[0]):
                    continue
                p = marked[0] + len(H) + WIDTH[code]
                cstrings = strings(b, p)
                if cstrings is None:
                    continue
                q = cstrings[-1]
                c['declaredDisplayAndHandle'] += 1
                for offset in (282, 310):
                    a = q + offset
                    if b.startswith(NAME + WORDS, a):
                        c['literalAt' + str(offset)] += 1
                        k = a + len(NAME)
                        result.append([d, i, code, q, a, k, k + 8, 'literal', None])
            for row in prior:
                p = row[9][-1] + 312
                if b.startswith(WORDS, p) and u16(b, p - 2) == row[-1] + 2:
                    known.add(row[-1] + 2)
                    c['learnedFromSequentialTag'] += 1
            for row in prior:
                q = row[9][-1]
                found = []
                for shift in (282, 310):
                    a = q + shift
                    if a + 10 <= len(b) and b.startswith(WORDS, a + 2) and u16(b, a) in known:
                        found.append((a, shift, u16(b, a)))
                if len(found) != 1:
                    c['noUniqueCandidate'] += 1
                    continue
                a, offset, tag = found[0]
                c['shortAt' + str(offset)] += 1
                c['shortTagNotHandlePlusTwo'] += tag != row[-1] + 2
                c['shiftedMatches'] += sum(b.startswith(WORDS, a + dx + 2)
                                           and u16(b, a + dx) in known for dx in (-2, 2))
                result.append([d, i, code, q, a, a + 2, a + 10, 'short', tag])
    totals = Counter()
    for c in by.values():
        totals.update(c)
    raw = json.dumps(sorted(result), separators=(',', ':')).encode()
    output.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=totals, byCode=by, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
