"""EXP-315. Check display symbol strings and text with no advance array."""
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
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 299, 314)]
from feature_nodes import inputs
from manager import string
from display_vectors import styles
from display_text import FONT_KIND, UNICODE, font_at


def string_at(b, a):
    if a < 0 or b[a:a + 3] != UNICODE:
        return None
    try:
        return string(b, a)
    except (AssertionError, IndexError, UnicodeError, struct.error):
        return None


def main(root, maps, dest):
    spans = []
    counts = defaultdict(Counter)
    size_variants = Counter()
    max_matrix_error = 0
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        for s in f['streams']:
            if s['type'] != 'DisplayLists':
                continue
            b = s['data']
            style_starts = {p for p, _, _, _ in styles(b)}
            for hit in re.finditer(FONT_KIND, b):
                z = hit.start() - 4
                font = font_at(b, z)
                if font is None:
                    continue
                a, _, font_end, _, _ = font
                k = font_end + 16
                t = k + 8
                if t + 41 > len(b):
                    continue
                size, kind = struct.unpack_from('<2I', b, k)
                mode = struct.unpack_from('<I', b, t + 24)[0]
                orient = b[t + 28]
                if kind == 19:
                    c['symbolHeaders'] += 1
                    widths = {(0, 0): 44, (1, 0): 78, (1, 1): 150}
                    width = widths.get((mode, orient))
                    if width is None:
                        c['symbolUnknownMode'] += 1
                        continue
                    q = t + width
                    first = string_at(b, q)
                    second = string_at(b, first[0]) if first is not None else None
                    if first is None or second is None:
                        c['symbolMissingStrings'] += 1
                        continue
                    end = second[0]
                    if size != 132 + end - q - 8:
                        c['symbolSizeMismatch'] += 1
                        continue
                    anchor = struct.unpack_from('<3d', b, t)
                    if not all(math.isfinite(v) and abs(v) < 1e4 for v in anchor):
                        c['symbolInvalidAnchor'] += 1
                        continue
                    c['symbols'] += 1
                    c['symbolBytes'] += end - k
                    size_variants[width] += 1
                    c['symbolNextStyle'] += end in style_starts
                    c['symbolShiftedNextStyle'] += (end - 1 in style_starts) + (end + 1 in style_starts)
                    c['symbolShiftedCString'] += sum(b[q + off:q + off + 3] == UNICODE
                                                     for off in (-2, 2))
                    if orient:
                        basis = struct.unpack_from('<9d', b, t + 29)
                        err = max(abs(sum(basis[i + p] * basis[j + p] for p in range(3)) - int(i == j))
                                  for i in (0, 3, 6) for j in (0, 3, 6))
                        max_matrix_error = max(max_matrix_error, err)
                        c['symbolAngleCopied'] += b[a + 12:a + 20] == b[t + 134:t + 142]
                        c['symbolUnitMatrix'] += err < 1e-8
                    spans.append([d, s['id'], code, 'symbol', k, t, q, first[0], end, width])
                elif kind == 18 and orient == 0:
                    q = t + 40
                    label = string_at(b, q)
                    if label is None:
                        continue
                    end = label[0]
                    # The zero list is an alternative to the counted array.
                    if b[end:end + 6] != bytes(6):
                        continue
                    c['noArrayCandidates'] += 1
                    units = len(label[1].encode('utf-16-le')) // 2
                    if size != (146 if code >= 11000 else 138) + 10 * units:
                        c['noArraySizeMismatch'] += 1
                        continue
                    c['noArrayLabels'] += 1
                    c['noArrayCodeUnits'] += units
                    c['noArrayBytes'] += end + 6 - k
                    c['noArrayFollowingOne'] += b[end + 6:end + 14] == struct.pack('<d', 1)
                    spans.append([d, s['id'], code, 'textNoArray', k, t, q, end, end + 6, units])
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(spans), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, symbolStringOffsets=size_variants,
                          basisMaxError=max_matrix_error,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
