"""EXP-271. Check displayed dimension repeats through four CStrings."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (203, 257)]
from display_dimension_settings import FIXED
from feature_nodes import inputs, string, u32

WIDTH = {4700: 75, 7000: 79, 8000: 79, 9000: 79, 10000: 79, 11000: 103,
         12000: 111, 13000: 115, 14000: 115, 15000: 115, 16000: 115,
         17000: 119, 18000: 119, 19000: 119}
MARK = bytes.fromhex('fffeff')


def declaration(s):
    x = s.encode()
    return struct.pack('<HHH', 65535, 1, len(x))+x


D = declaration('moDisplayRadialDim_c')
H = declaration('moSkDimHandleRadial_c')


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def short(b, p):
    return 0x8000 <= u16(b, p) < 65535


def bounds(b, a, code):
    if a < 2 or a+155 > len(b):
        return
    n = u32(b, a+151)
    p = a+FIXED[code]+4*n
    if n <= 64 and p+2 <= len(b):
        return p, n


def strings(b, q):
    positions = [q]
    try:
        for _ in range(4):
            if not b.startswith(MARK, q):
                return
            q, _ = string(b, q)
            if q > len(b):
                return
            positions.append(q)
    except (AssertionError, IndexError, UnicodeError, struct.error):
        return
    return positions


def main(root, maps, view_paths, dest):
    views = {}
    for view in view_paths:
        data = gzip.decompress(view.read_bytes())
        views.update({(d, i): set(r[7] for r in rs) for d, i, _, _, rs, *_ in json.loads(data)})
    counts = Counter()
    by_code = defaultdict(Counter)
    rows = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        if code not in FIXED:
            continue
        c = by_code[code]
        cfg = {s['name'].lower(): s['id'] for s in f['streams'] if s['type'] == 'Config-N'}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            i, b = s['id'], s['data']
            vi = views.get((d, cfg.get(s['name'].lower().removesuffix('-resolvedfeatures'))))
            templates = set()
            for m in re.finditer(re.escape(D), b):
                want = bounds(b, m.end(), code)
                if want is None:
                    continue
                p, _ = want
                if not b.startswith(H, p):
                    continue
                c['bothDeclarations'] += 1
                q = p+len(H)+WIDTH[code]
                if strings(b, q) is None:
                    c['rejectedDeclarationWidth'] += 1
                    continue
                c['checkedDeclarationWidth'] += 1
                templates.add(b[m.end():m.end()+32])
            seen = set()
            for t in sorted(templates):
                for m in re.finditer(re.escape(t), b):
                    a = m.start()
                    want = bounds(b, a, code)
                    if want is None or a in seen or not short(b, a-2):
                        continue
                    p, n = want
                    if not short(b, p):
                        continue
                    c['shortTagCandidates'] += 1
                    h = p+2
                    q = h+WIDTH[code]
                    c['widthMinusFour'] += strings(b, q-4) is not None
                    c['widthPlusFour'] += strings(b, q+4) is not None
                    c['widthMinusTwo'] += strings(b, q-2) is not None
                    c['widthPlusTwo'] += strings(b, q+2) is not None
                    end = strings(b, q)
                    if end is None:
                        continue
                    seen.add(a)
                    c['shortTagWithFourCStrings'] += 1
                    c['nonemptyCStrings'] += sum(z-a0 > 4 for a0, z in zip(end, end[1:]))
                    c['containedDiameterText'] += '<MOD-DIAM>'.encode('utf-16le') in b[q:end[-1]]
                    c['sameViewTableAvailable'] += vi is not None
                    if vi is not None:
                        ids = struct.unpack_from(f'<{n}I', b, a+155)
                        c['viewIdsCompared'] += n
                        c['viewIdsMatched'] += sum(id in vi for id in ids)
                        c['viewIdsShiftedMatched'] += sum(id+1 in vi for id in ids)
                    rows.append([d, i, code, a-2, a, a+151, a+155+4*n,
                                 p, h, end, u16(b, a-2), u16(b, p)])
    for c in by_code.values():
        counts.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(counts=counts, byCode=by_code,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    args = list(map(Path, sys.argv[1:]))
    main(args[0], args[1], args[2:-1], args[-1])
