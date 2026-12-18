"""Read the counted annotation property text and compare both character lists."""
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{i}') for i in (183, 203)]
from arrays import inputs, u16, u32
from feature_nodes import string


def tag(name):
    data = name.encode('ascii')
    return struct.pack('<HHH', 0xffff, 1, len(data)) + data


CAPTION = tag('moGenericText_c')
ARRAY = tag('moGenTextDataList_c') + tag('suObArray')
HEAD = tag('moTextDataLineHead_c')
CHAR = tag('moTextDataChar_c')
PROP = tag('moTextDataCustomProperty_c')
ATTACH = tag('moAttachPointData_c')


def check(buf, caption_at, list_at, stop):
    p = caption_at + len(CAPTION)
    _, caption = string(buf, p)
    src = caption.encode('utf-16le')
    q = list_at + len(ARRAY)
    count = u16(buf, q)
    assert 2 <= count < 2000
    ranges = []
    rows = []
    tags = {}

    def mark(a, z, field):
        assert a < z <= stop
        ranges.append([a, z, field])

    def wide(a, field):
        assert buf[a:a+3] == b'\xff\xfe\xff'
        z, text = string(buf, a)
        assert z <= stop
        mark(a, z, field)
        return z, text

    def typed(a, key, literal):
        if buf.startswith(literal, a):
            z = a + len(literal)
            mark(a, z, key + 'Declaration')
            return z
        code = u16(buf, a)
        assert 0x8000 <= code < 0xffff
        if key not in tags:
            assert code not in tags.values()
            tags[key] = code
        assert tags[key] == code
        mark(a, a + 2, key + 'Reference')
        return a + 2

    def head(a, text):
        start = a
        a = typed(a, 'lineHead', HEAD)
        z = a + 148
        lo, hi = struct.unpack_from('<2I', buf, a)
        assert lo <= hi < len(text)//2
        mark(a, a + 8, 'lineSourceBounds')
        mark(a + 8, a + 52, 'linePrefixUnknown')
        p, marker = wide(a + 52, 'lineMarker')
        assert marker == '$$.'
        mark(p, z, 'lineSuffixUnknown')
        rows.append([start, z, 'head', lo, hi])
        return z, (lo, hi)

    def char(a, text, second, bounds, nested):
        start = a
        a = typed(a, 'character', CHAR)
        z = a + 38
        i, j = struct.unpack_from('<2I', buf, a)
        assert i == j and bounds[0] <= i <= bounds[1]
        assert buf[a+36:z] == text[2*i:2*i+2]
        counts['nestedUnits' if nested else 'topUnits'] += 1
        for delta in (-1, 1):
            j = i + delta
            counts['shiftMatches'+str(delta)] += 0 <= j < len(text)//2 and buf[a+36:z] == text[2*j:2*j+2]
        if second is not None:
            counts['nestedMatchesUnchangedToken'] += buf[a+36:z] == second[2*i:2*i+2]
        mark(a, a + 8, 'characterIndexWords')
        mark(a + 8, a + 36, 'characterStyleUnknown')
        mark(a + 36, z, 'characterCodeUnit')
        rows.append([start, z, 'charInsideProperty' if nested else 'char', i])
        return z, i

    def property_row(a):
        start = a
        a = typed(a, 'property', PROP)
        lo, hi = struct.unpack_from('<2I', buf, a)
        assert 0 <= lo <= hi < len(src)//2
        mark(a, a + 8, 'propertySourceBounds')
        mark(a + 8, a + 40, 'propertyPrefixUnknown')
        p, token = wide(a + 40, 'propertyToken')
        assert token.encode('utf-16le') == src[2*lo:2*(hi+1)]
        p, form = wide(p, 'propertyBraceToken')
        m = re.fullmatch(r'([^:]+):"([^"]+)"', token)
        assert m and form == m[1] + ':{' + m[2] + '}'
        code0, code1, items = struct.unpack_from('<3H', buf, p)
        assert 0x8000 <= code0 < 0xffff and 0x8000 <= code1 < 0xffff
        if 'nestedTags' not in tags:
            tags['nestedTags'] = (code0, code1)
        assert tags['nestedTags'] == (code0, code1)
        assert items == 1 + len(form.encode('utf-16le'))//2
        mark(p, p + 4, 'nestedClassReferences')
        mark(p + 4, p + 6, 'nestedCount')
        text = form.encode('utf-16le')
        p, bounds = head(p + 6, text)
        assert bounds == (0, items - 2)
        for k in range(items - 1):
            p, index = char(p, text, token.encode('utf-16le'), bounds, True)
            assert index == k
        mark(p, p + 40, 'propertyAfterListUnknown')
        p, name = wide(p + 40, 'propertyName')
        assert name == m[2]
        p, tail = wide(p, 'propertyTailString')
        assert tail == ''
        counts['properties'] += 1
        for d in (-1, 1):
            counts['shiftedPropertyBounds'+str(d)] += token.encode('utf-16le') == src[2*(lo+d):2*(hi+d+1)]
        rows.append([start, p, 'property', lo, hi, items])
        return p, (lo, hi)

    counts = Counter()
    mark(q, q + 2, 'topCount')
    p, bounds = q + 2, None
    covered = Counter()
    marker = b'\xff\xfe\xff\x03$\0$\0.\0'

    def could_be_property(a):
        if buf[a+40:a+43] != b'\xff\xfe\xff':
            return False
        lo, hi = struct.unpack_from('<2I', buf, a)
        if not 0 <= lo <= hi < len(src)//2:
            return False
        _, token = string(buf, a+40)
        return re.fullmatch(r'[^:]+:"[^"]+"', token) and token.encode('utf-16le') == src[2*lo:2*(hi+1)]

    for _ in range(count):
        if buf.startswith(HEAD, p) or buf.startswith(marker, p+2+52):
            p, bounds = head(p, src)
            counts['topLines'] += 1
        elif buf.startswith(PROP, p) or could_be_property(p+2):
            p, (lo, hi) = property_row(p)
            assert bounds and bounds[0] <= lo <= hi <= bounds[1]
            covered.update(range(lo, hi + 1))
        else:
            p, at = char(p, src, None, bounds, False)
            covered[at] += 1
    expected = Counter(i for i in range(len(src)//2) if src[2*i:2*i+2] not in (b'\r\0', b'\n\0'))
    assert covered == expected
    assert counts['properties'] and p < stop
    return dict(caption=caption_at, countAt=q, afterList=p, attachAt=stop,
                sourceUnits=len(src)//2, topCount=count, counts=counts, rows=sorted(rows), ranges=sorted(ranges))


def main(root, maps):
    rows, errors = [], []
    for f in inputs(root, maps):
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures' or PROP not in s['data']:
                continue
            b = s['data']
            for m in re.finditer(re.escape(CAPTION), b):
                a = m.start()
                limit = b.find(ATTACH, m.end())
                if limit < 0 or b.find(PROP, m.end(), limit) < 0:
                    continue
                q = b.find(ARRAY, m.end(), limit)
                key = dict(file=f['sha'], stream=s['id'], code=f['version'])
                try:
                    assert q >= 0
                    rows.append(dict(**key, **check(b, a, q, limit)))
                except (AssertionError, ValueError, UnicodeError, struct.error) as error:
                    errors.append(dict(**key, caption=a, error=str(error)))
    return dict(annotations=rows, rejected=errors)


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
