"""EXP-314. Check display fonts, text strings, and per-character values."""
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
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 299)]
from feature_nodes import inputs
from manager import string
from display_vectors import styles

FONT_KIND = struct.pack('<I', 10)
UNICODE = bytes.fromhex('fffeff')
FONT_TAIL = struct.pack('<2d', 1, 0)


def font_at(b, z):
    a = z + 8
    p = a + 32
    if z < 0 or b[p:p + 3] != UNICODE:
        return None
    try:
        end, name = string(b, p)
    except (AssertionError, IndexError, UnicodeError, struct.error):
        return None
    if not name or end + 16 > len(b) or end - p + 94 != struct.unpack_from('<I', b, z)[0]:
        return None
    if b[end:end + 16] != FONT_TAIL:
        return None
    v = struct.unpack_from('<dIddI', b, a)
    if not all(math.isfinite(t) for t in (v[0], v[2], v[3])) or v[4]:
        return None
    return a, p, end, name, v


def main(root, maps, dest):
    counts = defaultdict(Counter)
    saved = []
    reuse = defaultdict(Counter)
    max_error = 0
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        for s in f['streams']:
            if s['type'] != 'DisplayLists':
                continue
            b = s['data']
            starts = {z for _, _, z, _ in styles(b)}
            for hit in re.finditer(FONT_KIND, b):
                z = hit.start() - 4
                font = font_at(b, z)
                if font is None:
                    continue
                a, p, end, name, v = font
                k = end + 16
                c['fonts'] += 1
                c['styledFonts'] += z in starts
                c['fontBytes'] += k - z
                c['defaultSizeWord'] += v[0] == -1
                c['fontAngleNonzero'] += v[2] != 0
                c['shiftedCStringMatches'] += sum(b[p + shift:p + shift + 3] == UNICODE
                                                  for shift in (-2, 2))
                saved.append([d, s['id'], code, 'font', z, a, p, end, k])
                if k + 48 > len(b):
                    continue
                size, kind = struct.unpack_from('<2I', b, k)
                if kind != 18:
                    continue
                c['afterFont18'] += 1
                t = k + 8
                orient = b[t + 28]
                if orient not in (0, 1):
                    c['unsupportedLayout'] += 1
                    continue
                q = t + (146 if orient else 40)
                if q + 4 > len(b) or b[q:q + 3] != UNICODE:
                    c['noDeclaredString'] += 1
                    continue
                try:
                    r, text = string(b, q)
                except (AssertionError, IndexError, UnicodeError, struct.error):
                    c['invalidString'] += 1
                    continue
                if r + 6 > len(b):
                    c['shortCount'] += 1
                    continue
                units = (r - q - 4) // 2
                w, n = struct.unpack_from('<HI', b, r)
                if (w, n) == (0, 0):
                    c['noAdvanceList'] += 1
                    continue
                if w != 1 or units != n or r + 6 + 4 * n > len(b):
                    c['invalidCount'] += 1
                    continue
                if size != (146 if code >= 11000 else 138) + 10 * n:
                    c['differentSizeWord'] += 1
                    continue
                values = struct.unpack_from(f'<{n}f', b, r + 6)
                if not all(math.isfinite(x) and 0 <= x <= 1e4 for x in values):
                    c['invalidAdvance'] += 1
                    continue
                xy = struct.unpack_from('<3d', b, t)
                if not all(math.isfinite(x) and abs(x) < 1e4 for x in xy):
                    c['invalidAnchor'] += 1
                    continue
                c['textWithAdvances'] += 1
                c['codeUnits'] += n
                c['textBytes'] += r + 6 + 4 * n - k
                for (unit,), value in zip(struct.iter_unpack('<H', b[q + 4:r]), values):
                    reuse[name, v[0], unit][value] += 1
                c['shiftedTextCStringMatches'] += sum(b[q + shift:q + shift + 3] == UNICODE
                                                      for shift in (-2, 2))
                if orient:
                    c['orientedText'] += 1
                    basis = struct.unpack_from('<9d', b, t + 29)
                    err = max(abs(sum(basis[i + l] * basis[j + l] for l in range(3)) - int(i == j))
                              for i in (0, 3, 6) for j in (0, 3, 6))
                    max_error = max(max_error, err)
                    c['unitBasis'] += err < 1e-8
                    c['sameFontAndTextAngleBytes'] += b[a + 12:a + 20] == b[t + 134:t + 142]
                last = r + 6 + 4 * n
                saved.append([d, s['id'], code, 'text', k, t, q, r, r + 6, last, orient, n])
    total = Counter()
    for c in counts.values():
        total.update(c)
    unique = [v for v in reuse.values() if sum(v.values()) > 1]
    raw = json.dumps(sorted(saved), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, basisMaxError=max_error,
                          repeatedGlyphGroups=len(unique),
                          repeatedGlyphGroupsWithOneAdvance=sum(len(v) == 1 for v in unique),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
