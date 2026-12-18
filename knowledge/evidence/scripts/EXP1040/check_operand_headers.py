"""Compare compiled equation headers with the saved formula text."""
import base64
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import struct
import sys

EVIDENCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EVIDENCE / 'EXP222'))
from equations import LHS, MGR, OP, SIDE, count, declare, inputs, relation_rows, string, u16

WIDE = b'\xff\xfe\xff'
GLOBAL = declare('moRelGlobalVar_c')
TOKEN = re.compile(
    r'"[^"\r\n]*"|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?'
    r'(?:[ ]*(?:mm|cm|m|in|ft|deg|rad|°))?|[A-Za-z_][A-Za-z_0-9]*|[^\s]'
)
STRING_ERRORS = (AssertionError, ValueError, UnicodeError, IndexError, struct.error)


def typed_text(b, p, stop, declaration):
    if p + 2 > stop:
        return None
    tag = u16(b, p)
    if b.startswith(declaration, p):
        a = p + len(declaration)
    elif 0x8000 <= tag < 0xffff:
        a = p + 2
    else:
        return None
    if not b.startswith(WIDE, a):
        return None
    try:
        z, s = string(b, a)
    except STRING_ERRORS:
        return None
    return (tag, a, z, s) if z <= stop else None


def modern_pair(b, q, stop, quoted):
    copies = []
    for m in re.finditer(re.escape(WIDE), b[q + 2:stop]):
        p = q + 2 + m.start()
        try:
            z, name = string(b, p)
        except STRING_ERRORS:
            continue
        if z <= stop and name == quoted:
            copies.append((p, z))
    candidates = []
    for p, z in copies:
        for a, e in copies:
            if a != z + 16:
                continue
            op = typed_text(b, e + 14, stop, OP)
            candidates.append((p, z, a, e, op))
    return candidates


def original(root, maps):
    g = json.loads(gzip.decompress((EVIDENCE / 'EXP222' / 'ranges.json.gz').read_bytes()))
    selected = {(h, i): (rows, modern) for h, i, _, _, rows, modern in g['ranges'] if rows}
    for part in inputs(root, maps):
        for s in part['streams']:
            index = selected.get((part['sha'], s['id']))
            if index:
                yield part['sha'], part['version'], s['id'], s['data'], *index


def net(lines):
    for line in lines:
        h, code, i, data = json.loads(line)
        b = base64.b64decode(data, validate=True)
        p, n = count(b, b.index(MGR) + len(MGR))
        rows = relation_rows(b, p, n)
        yield h, code, i, b, rows, b.startswith(SIDE, rows[0][2] + 6)


def study(fixtures):
    totals = Counter()
    by_code = defaultdict(Counter)
    out = []
    for h, code, i, b, rows, modern in fixtures:
        tag = None
        for j, (p, a, e, _) in enumerate(rows):
            where = Counter()
            z, expr = string(b, a)
            assert z == e
            lt = LHS.match(expr)
            assert lt
            lhs = lt[1]
            rhs_count = len(TOKEN.findall(expr[lt.end() - 1:]))
            stop = rows[j + 1][0] if j + 1 < len(rows) else len(b)
            if not modern:
                assert u16(b, z) == 0
                where['olderTextRows'] += 1
                totals.update(where)
                by_code[code].update(where)
                continue
            literal = b.startswith(SIDE, z + 6)
            q = z + 6 + (len(SIDE) if literal else 2)
            if not literal:
                side_tag = u16(b, z + 6)
                assert tag in (None, side_tag)
                tag = side_tag
            first_count = u16(b, q)
            where[f'firstCount{first_count}'] += 1
            if first_count != 1:
                totals.update(where)
                by_code[code].update(where)
                continue
            record = dict(file=h, code=code, stream=i, relation=p, sideCount=q)
            records = modern_pair(b, q, stop, '"' + lhs + '"') if code >= 8000 else []
            if code >= 8000:
                assert len(records) == 1
                l, le, r, re_, op = records[0]
                assert op is not None and op[3] == '='
                first = struct.unpack_from('<4I', b, le)
                second = struct.unpack_from('<IIHHH', b, re_)
                assert first == (1, 0, len(lhs.encode('utf-16-le')) // 2 + 2, int('@' not in lhs))
                assert second[:2] == (0, 1)
                assert tag is None or second[3] == tag
                assert second[-1] == rhs_count
                for delta in (-2, 2):
                    shifted = typed_text(b, re_ + 14 + delta, stop, OP)
                    where['shiftedEquals'] += bool(shifted and shifted[3] == '=')
                where['modernChecked'] += 1
                where['dimensionLHS' if '@' in lhs else 'globalLHS'] += 1
                where['literalOperator' if op[0] == 65535 else 'shortOperator'] += 1
                record.update(layout='paired', firstText=[l, le], secondText=[r, re_],
                              operator=[re_ + 14, *op[1:3]], countAt=re_ + 12,
                              compileCount=second[-1], wordsAt=[le, re_], unassignedWordAt=re_ + 8)
            elif code in (6000, 7000):
                g = q + 2
                k = g + (len(GLOBAL) if b.startswith(GLOBAL, g) else 2)
                assert b.startswith(GLOBAL, g) or 0x8000 <= u16(b, g) < 0xffff
                assert u16(b, k) == 0
                le, bare = string(b, k + 2)
                l = le + 16
                le2, quoted = string(b, l)
                assert quoted == '"' + lhs + '"'
                side_tag, n = struct.unpack_from('<HH', b, le2)
                assert side_tag >= 0x8000 and (tag is None or tag == side_tag)
                op = typed_text(b, le2 + 4, stop, OP)
                assert op is not None
                assert n == rhs_count
                where['legacyCountChecked'] += 1
                if code == 7000:
                    assert bare == lhs and op[-1] == '='
                    assert struct.unpack_from('<4I', b, le) == (1, 1, 1, 7)
                    where['legacyUnquotedLHS'] += 1
                else:
                    assert bare == op[-1] == ''
                    assert struct.unpack_from('<4i', b, le) == (8, -1, -1, -1)
                    where['legacyEmptyStrings'] += 1
                for delta in (-2, 2):
                    shifted = typed_text(b, le2 + 4 + delta, stop, OP)
                    where['shiftedLegacyOp'] += bool(shifted and shifted[-1] == op[-1])
                record.update(layout='earlier', firstText=[k + 2, le], secondText=[l, le2],
                              operator=[le2 + 4, *op[1:3]], countAt=le2 + 2, compileCount=n)
            else:
                raise AssertionError((h[:8], code, i, p))
            out.append(record)
            totals.update(where)
            by_code[code].update(where)
    return dict(total=totals, bySaveCode=by_code, rows=sorted(
        out, key=lambda r: (r['file'], r['stream'], r['relation'])))


if __name__ == '__main__':
    with open(sys.argv[3]) as stream:
        report = dict(original=study(original(*map(Path, sys.argv[1:3]))), net=study(net(stream)))
    print(json.dumps(report, indent=1, sort_keys=True))
