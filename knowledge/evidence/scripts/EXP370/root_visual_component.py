"""EXP-370. Read the root component and its appearance boundary."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (317, 327, 368)]
from repeated_appearances import appearance, prefix
from visual_state_keys import FEATURE, HOLDER, declaration, inputs, views
from component_appearance import wide

UNIT = declaration('moUnitComponent_c')
ATTR = declaration('visStateVisualPropertiesAttribute_c')
STATE = declaration('visStateVisualStateAttribute_c')
PROPS = declaration('moVisualProperties_c')
WIDTH = {4400: 59, 4700: 55, 6000: 55, 7000: 55, 8000: 55, 9000: 55, 10000: 55,
         11000: 79, 12000: 87, 13000: 91, 14000: 91, 15000: 91, 16000: 91,
         17000: 95, 18000: 95, 19000: 95}
TAIL = {6000: 36, 7000: 36, 8000: 36, 9000: 36, 10000: 40, 11000: 44, 12000: 44,
        13000: 44, 14000: 152, 15000: 156, 16000: 156, 17000: 160, 18000: 160}


def root(b, x, code):
    k = x + len(FEATURE if code == 4400 else HOLDER)
    a = k + len(UNIT)
    q = a + WIDTH[code]
    p = q + len(ATTR)
    if not b.startswith(UNIT, k) or not b.startswith(ATTR, q):
        return
    if b[a:a + 35] != b'\0' * 35:
        return
    if code >= 11000 and b[a + 43:a + 59] != b'\xff' * 16:
        return
    if struct.unpack_from('<I', b, p)[0] != 1:
        return
    return k, a, q, p, p + 4


def tail(b, x, stop, code):
    spans = []

    def expect(a, empty=False):
        row = wide(b, a, stop)
        if row is None or empty and row[1]:
            raise ValueError
        z, _ = row
        spans.append((a, z))
        return z

    try:
        if code <= 13000:
            if stop - x != TAIL[code] or b[x + 32:x + 36] != b'\xff' * 4:
                return
            for q in (8, 20):
                expect(x + q, True)
        elif code <= 18000:
            if stop - x != TAIL[code]:
                return
            inc = 0 if code == 14000 else 4
            if b[x + 140 + inc:x + 144 + inc] != b'\xff' * 4:
                return
            for q in (4, 8, 12, 108, 116 + inc, 128 + inc):
                expect(x + q, True)
        else:
            if b[x + 40:x + 44] != b'\xff' * 4:
                return
            for q in (4, 16, 28):
                expect(x + q, True)
            u = x + 248
            for _ in range(5):
                u = expect(u)
            u = expect(u + 4)
            u = expect(u, True)
            u = expect(u + 28, True)
            u = expect(u, True)
            u = expect(u + 8, True)
            u = expect(u, True)
            u = expect(u, True)
            if u != stop:
                return
    except (ValueError, struct.error, IndexError):
        return
    return spans


def main(fixtures, maps, keys, out):
    raw = json.loads(gzip.decompress(keys.read_bytes()))
    refs = {(d, i, j): (c, u) for d, i, j, c, _, _, _, _, _, u, _ in raw}
    by_code = defaultdict(Counter)
    rows = []
    for f in inputs(fixtures, maps):
        d = f['sha']
        for s in f['streams']:
            for j, b in views(s):
                ref = refs.pop((d, s['id'], j), None)
                if ref is None:
                    continue
                code, x = ref
                c = by_code[code]
                w = root(b, x, code)
                c['keyTables'] += 1
                if w is None:
                    continue
                k, a, q, p, z = w
                c['rootHeads'] += 1
                c['shiftedRootHeads'] += sum(root(b, x + h, code) is not None for h in (-2, 2))
                c['rootLastThreeWordsOneOneTwo'] += struct.unpack_from('<3I', b, q - 12) == (1, 1, 2)
                first = b.find(STATE, z)
                heading = [x, k, a, q, p, z]
                found = []
                if b.startswith(PROPS, z) and first >= 0:
                    o = z + len(PROPS)
                    c['literalProperty'] += 1
                    r = prefix(b, o + 12)
                    if r is not None:
                        v = appearance(b, r[-1], first)
                        if v:
                            end = v[0][-1]
                            c['matchedAppearance'] += 1
                            spans = tail(b, end, first, code)
                            if spans is not None:
                                c['checkedTails'] += 1
                                c['tailStrings'] += len(spans)
                                c['checkedTailBytes'] += first - end
                                c['shiftedTails'] += sum(tail(b, end + h, first, code) is not None
                                                        for h in (-2, 2))
                                found = [end, first, first + len(STATE), spans]
                                if code == 19000:
                                    rgb = struct.unpack_from('<3f', b, end + 56)
                                    c['lateTriplesFiniteUnitInterval'] += all(
                                        math.isfinite(x) and 0 <= x <= 1 for x in rgb)
                elif code == 4400 and first == z + 2 and b[z:first] == b'\0\0':
                    c['nullProperty'] += 1
                    found = [z, first, first + len(STATE), []]
                rows.append([d, s['id'], j, code, heading, found])
    assert not refs
    total = Counter()
    for c in by_code.values():
        total.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=by_code, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
