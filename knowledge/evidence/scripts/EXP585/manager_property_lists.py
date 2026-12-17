"""EXP-585. Bound the custom-property rows in CMgr."""
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (191, 203, 330)]
from external_document_spans import declaration
from feature_nodes import inputs
from manager import string

LIST = re.compile(re.escape(declaration('moCustomPropertyList')))
WIDE = b'\xff\xfe\xff'
LABEL = 'User Generated'.encode('utf-16le')
ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def wide(b, p):
    if not b.startswith(WIDE, p):
        raise ValueError('wide string marker')
    return string(b, p)


def rows(b, start, count, between=12):
    if count > 4096:
        raise ValueError('property count')
    fields, out = [], []
    p = start
    for j in range(count):
        if j:
            fields.append([p, p+between, 'betweenPropertiesUnknown'])
            p += between
        a, name = wide(b, p)
        c, kind = wide(b, a)
        d, value = wide(b, c)
        first, second = struct.unpack_from('<II', b, d)
        z, text = wide(b, d+8)
        if not name or not kind or first != 1 or not name.isprintable():
            raise ValueError('property row')
        fields.extend([[p, a, 'propertyName'], [a, c, 'propertyTypeText'], [c, d, 'propertyFirstValue'],
                       [d, d+4, 'firstPropertyWordUnknown'], [d+4, d+8, 'secondPropertyWordUnknown'],
                       [d+8, z, 'propertySecondValue']])
        out.append((name, kind, value, text, second))
        p = z
    if len({row[0] for row in out}) != count:
        raise ValueError('duplicate property name')
    return fields, out, p


def ole_text(b):
    # MS-OLEPS user-defined section. Only compare UTF-8 VT_LPSTR values.
    try:
        if u32(b, 24) != 2:
            return {}
        p = u32(b, 64)
        n = u32(b, p+4)
        if p+8+8*n > len(b):
            return {}
        entries = {k: p+q for k, q in struct.iter_unpack('<II', b[p+8:p+8+8*n])}
        p = entries[0]
        n = u32(b, p)
        out = {}
        p += 4
        for _ in range(n):
            k, size = struct.unpack_from('<II', b, p)
            if size == 0 or p+8+size > len(b) or b[p+7+size]:
                return {}
            name = b[p+8:p+7+size].decode('utf-8')
            p += 8+size
            q = entries[k]
            if u32(b, q) != 30:
                continue
            size = u32(b, q+4)
            if size == 0 or q+8+size > len(b) or b[q+7+size]:
                return {}
            out[name] = b[q+8:q+7+size].decode('utf-8')
        return out
    except ERRORS:
        return {}


def main(root, maps, target):
    totals = Counter()
    codes = defaultdict(Counter)
    found = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        summary = {}
        for s in f['streams']:
            if 'Summary' in s['type']:
                summary.update(ole_text(s['data']))
        for s in f['streams']:
            if s['type'] != 'CMgr':
                continue
            b = s['data']
            for m in LIST.finditer(b):
                a, p = m.span()
                c = Counter(declarations=1)
                n = u32(b, p)
                found_label = b[a-len(LABEL):a] == LABEL
                c['precededByUserGeneratedLabel'] += found_label
                if not n and found_label and p+6 <= len(b):
                    short = struct.unpack_from('<H', b, p+4)[0]
                    if 0x8000 <= short < 65535:
                        c['emptyTables'] += 1
                        found.append([sha, s['id'], [[a, p, 'class'], [p, p+4, 'count']]])
                if n and found_label:
                    try:
                        fields, rr, z = rows(b, p+4, n)
                    except ERRORS:
                        c['unclosedNonemptyTables'] += 1
                    else:
                        c['nonemptyTables'] += 1
                        c['rows'] += len(rr)
                        for sh in (-2, 2):
                            try:
                                _, _, end = rows(b, p+4+sh, n)
                            except ERRORS:
                                continue
                            c[f'rowsAt{sh}'] += end == z
                        if n > 1:
                            c['interRowControlTables'] += 1
                            for width in (8, 16):
                                try:
                                    _, _, end = rows(b, p+4, n, width)
                                except ERRORS:
                                    continue
                                c['interRowWidth'+str(width)] += end == z
                        for name, kind, value, text, second in rr:
                            c['nameInOLEText'] += name in summary
                            c['firstValueExactInOLEText'] += name in summary and summary[name] == value
                            c['secondValueExactInOLEText'] += name in summary and summary[name] == text
                            c['storedValuesEqual'] += value == text
                            c['typeTextLiteralText'] += kind.casefold() == 'text'
                            c['firstValueExpressionPrefix'] += value.startswith(('$PRP', 'SW-', '='))
                            c['secondValueExpressionPrefix'] += text.startswith(('$PRP', 'SW-', '='))
                            c['nonzeroSecondWord'] += second != 0
                        found.append([sha, s['id'], [[a, p, 'class'], [p, p+4, 'count'], *fields]])
                totals.update(c)
                codes[code].update(c)
    raw = json.dumps(sorted(found), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=totals, byCode=codes, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
