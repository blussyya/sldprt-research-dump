"""EXP-591. Bound literal from-end specifications against the next feature."""
import hashlib
import json
import lzma
import re
import struct
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 191, 203, 330)]
from arrays import u16
from external_document_spans import declaration
from feature_nodes import candidates, features_tag, inputs, xml

CLASS = declaration('moFromEndSpec_c')
DECLARED = re.compile(re.escape(CLASS))
NAME = re.compile(rb'[a-zA-Z_][a-zA-Z0-9_]{3,64}')
BASELINE = bytes(28)+b'\xff'*4
OFFSET_CANDIDATE = struct.pack('<d', 1e-5)
ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def class_end(b, start):
    if b.startswith(b'\xff\xff\x01\x00', start) and start+6 <= len(b):
        n = u16(b, start+4)
        end = start+6+n
        if 4 <= n <= 64 and end <= len(b) and NAME.fullmatch(b[start+6:end]):
            return end, 'literalNextClass'
    if 0 <= start and start+2 <= len(b) and 0x8000 <= u16(b, start) < 65535:
        return start+2, 'shortNextClass'


def main(root, maps, target):
    counts = Counter()
    codes = defaultdict(Counter)
    out = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        streams = {s['type']: s for s in f['streams']}
        keys = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        names = {(int(x.get('id')), x.get('Name')): x.tag for x in xml(keys) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            declared = list(DECLARED.finditer(b))
            if not declared:
                continue
            try:
                tag = features_tag(b)
                rr = [(a, names[k, name]) for a, _, k, name in candidates(b, tag) if (k, name) in names]
            except ERRORS:
                rr = []
            indexed = [a for a, _ in rr]
            c = Counter(declarations=len(declared))
            for m in declared:
                a, p = m.span()
                z = p+32
                if z > len(b):
                    c['truncated'] += 1
                    continue
                baseline = b[p:z] == BASELINE
                c['zeroThenMinusOne'] += baseline
                c['at20F64TenMicrometres'] += b[p+20:p+28] == OFFSET_CANDIDATE
                c['at24F64TenMicrometres'] += b[p+24:z] == OFFSET_CANDIDATE
                j = bisect_left(indexed, p)
                c['previousIndexedExtrusion'] += j > 0 and rr[j-1][1] == 'Extrusion'
                next_feature = indexed[j] if j < len(indexed) else None
                end = class_end(b, z)
                if z == len(b):
                    c['exactStreamEnd'] += 1
                elif end is not None and end[0] == next_feature:
                    c[end[1]] += 1
                    for sh in (-2, 2):
                        alt = class_end(b, z+sh)
                        c[f'nextAt{sh}'] += alt is not None and alt[0] == next_feature
                else:
                    c['unconfirmedBoundary'] += 1
                    continue
                c['confirmedBoundaries'] += 1
                c['confirmedBaseline'] += baseline
                c['confirmedRowsAt20TenMicrometres'] += b[p+20:p+28] == OFFSET_CANDIDATE
                fields = [[a, p, 'class'], [p, p+4, 'modeWordUnknown'],
                          [p+4, p+20, 'bodyWordsUnknown'], [p+20, p+28, 'lateBodyWordsUnknown'],
                          [p+28, z, 'lastWordUnknown']]
                out.append([sha, s['id'], fields])
            counts.update(c)
            codes[code].update(c)
    raw = json.dumps(sorted(out), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=codes, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
