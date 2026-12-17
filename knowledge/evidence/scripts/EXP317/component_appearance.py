"""EXP-317. Check appearance fields in component property bodies."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 301)]
from feature_nodes import inputs
from manager import string
from component_property_rows import WIDE


def wide(b, a, end):
    if a + 4 > end or b[a:a + 3] != WIDE:
        return None
    try:
        z, name = string(b, a)
    except (AssertionError, IndexError, UnicodeError, struct.error):
        return None
    return (z, name) if z <= end else None


def appearance(b, last, stop):
    if last + 36 > stop:
        return None
    mode = struct.unpack_from('<I', b, last + 16)[0]
    leading = []
    base = last + 40
    if mode == 1:
        pair = struct.unpack_from('<2d', b, last + 20)
        if not (math.isfinite(pair[0]) and pair[0] == pair[1]):
            return None
        start = last + 124
        first = wide(b, start, stop)
        if first is None:
            return None
        base = first[0] + 42
        if b[base:base + 4] == bytes.fromhex('01000000'):
            base += 4
        leading = [start, first[0]]
    extra = wide(b, base, stop)
    if extra is None:
        return None
    a = extra[0] + 16
    name = wide(b, a, stop)
    if name is None:
        return None
    x = name[0]
    t = x + 81
    texture = wide(b, t, stop)
    if texture is None:
        return None
    u = texture[0] + 12
    detail = wide(b, u, stop)
    if detail is None:
        return None
    v = detail[0]
    at = v + 68
    if at + 12 > stop:
        return None
    if struct.unpack_from('<2f', b, at - 8) != (90, 1):
        return None
    extra2 = wide(b, at + 8, stop)
    if not extra2:
        return None
    vals = struct.unpack_from('<2f', b, at)
    if not (math.isfinite(vals[0]) and vals[0] == vals[1]):
        return None
    return [base, extra[0], a, x, t, texture[0], u, v, at, at + 8, extra2[0]], name[1], leading


def main(root, maps, rows, dest):
    loaded = json.loads(gzip.decompress(rows.read_bytes()))
    wanted = {(d, i): (end, rs) for d, i, _, _, _, end, n, rs in loaded if n}
    by_code = defaultdict(Counter)
    widths = Counter()
    saved = []
    rejected = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = by_code[code]
        for s in f['streams']:
            key = d, s['id']
            if key not in wanted:
                continue
            end, rs = wanted.pop(key)
            b = s['data']
            for j, (row, body, _, _, _, last, _, _) in enumerate(rs):
                stop = rs[j + 1][0] if j + 1 < len(rs) else end
                c['rows'] += 1
                app = appearance(b, last, stop)
                if app is None:
                    rejected.append([d[:8], s['id'], code, row, last, stop])
                    continue
                offsets, name, leading = app
                c['extended' if leading else 'compact'] += 1
                c['extendedWithAddedWord'] += bool(leading and offsets[0] == leading[-1] + 46)
                x = offsets[3]
                paint = struct.unpack_from('<I', b, x + 1)[0]
                top = struct.unpack_from('<I', b, body)[0]
                c['checked'] += 1
                c['nonemptyAppearanceStrings'] += bool(name)
                c['sameRGB'] += paint == (top & 0xffffff)
                c['paintTag'+str(b[x])] += 1
                c['firstAndFifthF32One'] += (struct.unpack_from('<f', b, x + 5)[0] == 1
                                             and struct.unpack_from('<f', b, x + 21)[0] == 1)
                c['shiftedNameMarkers'] += sum(b[offsets[2] + shift:offsets[2] + 3 + shift] == WIDE
                                               for shift in (-2, 2))
                c['afterPrefixBytes'] += offsets[-1] - last
                widths[offsets[-1] - last] += 1
                saved.append([d, s['id'], code, row, body, last, *offsets, stop, leading])
    assert not wanted
    total = Counter()
    for c in by_code.values():
        total.update(c)
    raw = json.dumps(sorted(saved), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=by_code, widths=widths, rejected=rejected,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
