"""EXP-551. Read counted cut-list property tables and compare their XML copies."""
import hashlib
import json
import lzma
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from struct import Struct, unpack_from

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP170'))
from names import inputs

MARK = re.compile(b'\xff\xfe\xff')
U32 = Struct('<I')


def u32(b, p):
    return U32.unpack_from(b, p)[0]


def string(b, a):
    if b[a:a+3] != MARK.pattern or a+4 > len(b):
        return
    p = a+4
    n = b[p-1]
    if n == 255:
        if p+2 > len(b):
            return
        n, = unpack_from('<H', b, p)
        p += 2
        if n == 65535:
            if p+4 > len(b):
                return
            n = u32(b, p)
            p += 4
    z = p+2*n
    if z > len(b):
        return
    try:
        s = b[p:z].decode('utf-16le')
    except UnicodeDecodeError:
        return
    if not s or all(c.isprintable() or c in '\r\n\t' for c in s):
        return a,z,s


def property_row(b, p):
    name = string(b, p)
    if name is None or not name[2]:
        return
    kind = string(b, name[1])
    if kind is None or not kind[2]:
        return
    expression = string(b, kind[1])
    if expression is None or expression[1]+8 > len(b):
        return
    x = expression[1]
    if u32(b, x) > 16 or not (u32(b, x+4) < 256 or u32(b, x+4) == 0xffffffff):
        return
    value = string(b, x+8)
    if value is not None:
        return name,kind,expression,value


def xml_properties(f, counts):
    result = {}
    for s in f['streams']:
        if s['type'] != 'Config-N-Cutlist-Properties.xml':
            continue
        counts['xmlStreams'] += 1
        b = s['data']
        if b'<!DOCTYPE' in b:
            continue
        root = ET.fromstring(b)
        for feature in root.findall('./Feature'):
            for p in feature.findall('./CustomProperty'):
                fields = p.attrib
                if 'Description' not in fields:
                    continue
                key = (fields['Name'], fields['Type'], fields['Description'])
                v = (feature.attrib.get('Name'), p.text, fields.get('PropertyEditable'))
                result.setdefault(key, set()).add(v)
                counts['xmlRows'] += 1
    return result


def reference(s):
    if not (s.startswith('"SW-') and s.endswith('"')):
        return
    key,sep,rest = s[4:-1].partition('@@@')
    feature,split,document = rest.rpartition('@')
    if sep and split and feature and document:
        return key,feature


def walk(b, p, n):
    rows = []
    for i in range(n):
        row = property_row(b, p)
        if row is None:
            return
        rows.append(row)
        q = row[-1][1]
        if i == n-1:
            return rows
        starts = [v for v in (q+12, q+14) if b[v:v+3] == MARK.pattern]
        if len(starts) != 1:
            return
        p = starts[0]


def number(s):
    try:
        return float((s or '').strip().replace(',', '.'))
    except ValueError:
        return


def scan(f, counts, by_code, lengths):
    xml = xml_properties(f, counts)
    for s in f['streams']:
        if s['type'] not in ('Config-N-ResolvedFeatures', 'Config-N'):
            continue
        b = s['data']
        cursor = 0
        for hit in MARK.finditer(b):
            start = hit.start()
            if start < cursor+4:
                continue
            n = u32(b, start-4)
            if not 1 <= n <= 1024:
                continue
            rows = walk(b,start,n)
            if rows is None:
                continue
            matches = [xml.get(tuple(x[2] for x in row[:3]), set()) for row in rows]
            links = [r[1] for row in rows if (r := reference(row[2][2])) and r[0] == row[0][2]]
            if not any(matches) and not (len(links) >= 2 and len(set(links)) == 1):
                continue
            cursor = rows[-1][-1][1]
            counts['tables'] += 1
            by_code[int(f['version'])] += 1
            lengths[n] += 1
            counts['rows'] += n
            counts['matchingLinkedNames'] += len(links)
            spans = [(start-4,start,'rowCount')]
            for i, (name,kind,expr,value) in enumerate(rows):
                for (p,z,_), label in zip((name,kind,expr), ('name','type','expression')):
                    spans.append((p,z,label+'CString'))
                x = expr[1]
                flag = u32(b,x)
                word = u32(b,x+4)
                counts['secondWordAllOnes'] += word == 0xffffffff
                if matches[i]:
                    counts['xmlTriples'] += 1
                    names, values, edits = map(set, zip(*matches[i]))
                    if len(edits) == 1 and next(iter(edits)) in ('TRUE','FALSE'):
                        expected = int(next(iter(edits)) == 'TRUE')
                        counts['xmlEditabilityChecks'] += 1
                        counts['xmlEditabilityMatches'] += flag == expected
                        counts['editableMatchAtPlus4'] += word == expected
                        counts['editableMatchAtMinus4'] += u32(b,x-4) == expected
                    link = reference(expr[2])
                    if link is not None and len(names) == 1:
                        counts['xmlFeatureLinkChecks'] += 1
                        counts['xmlFeatureLinkMatches'] += link[1] in names
                    if len(values) == 1:
                        xml_value = next(iter(values))
                        src, dst = number(value[2]), number(xml_value)
                        if src is not None and dst is not None and abs(dst) > .005:
                            counts['nonzeroNumericChecks'] += 1
                            for scale in (1, 1000, 1000000, 1000000000, 1/.0254, 1/.0254**2):
                                if abs(src*scale-dst) <= .00500001:
                                    counts['nonzeroNumericSameOrFormatted'] += 1
                                    break
                        counts['sameXMLValue'] += value[2] == (xml_value or '')
                spans.extend([(x,x+4,'editableWord'), (x+4,x+8,'secondWordUnknown'),
                              (value[0],value[1],'savedValueCString')])
                if i+1 < n:
                    end = rows[i+1][0][0]
                    counts['separator'+str(end-value[1])] += 1
                    spans.append((value[1],end,'separatorUnknown'))
            assert all(a < z == q for (a,z,_),(q,_,_) in zip(spans, spans[1:]))
            assert spans[-1][1] == cursor
            yield [f['sha'][:8], s['id'], spans]


def main():
    root, maps, target = map(Path, sys.argv[1:])
    counts, by_code, lengths = Counter(), Counter(), Counter()
    rows = [row for f in inputs(root,maps) for row in scan(f,counts,by_code,lengths)]
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=by_code, tableLengths=lengths,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
