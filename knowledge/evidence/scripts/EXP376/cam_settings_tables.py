"""EXP-376. Read counted settings in the CAMWorks document archive."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 191, 206)]
from arrays import inputs
from cam import BODY, CANDIDATE, string

TABLES = ('MWDocSettings', 'MWNodeDisplaySettings', 'MWConfigSettings',
          'MWAdv3AxisSettings', 'MWEdmFeatSettings', 'MWWireEDMColorSettings', 'MWRebuildSettings',
          'MWVRMLWriterSettings', 'MWTurnColorSettings', 'MWSimulationSettings',
          'MWOpernSettings', 'MWColorSettings', 'MWFeatSettings')
CHILD = 'MWTurnFeatSettings'
NEXT = 'MWConfigurationManager'
VALUE = {'MWIntValue': 'word32', 'MWColorValue': 'word32', 'MWStringValue': 'CString',
         'MWDoubleValue': 'bytes8', 'MWPointValue': 'bytes8'}
OBJECT = b'\x05\x80'
WIDE = b'\xff\xfe\xff'


def literal(b, p):
    m = CANDIDATE.match(b, p)
    if m is not None and len(m[3]) >= m[2][0]:
        q = p + 6 + m[2][0]
        return q, b[p + 6:q].decode('ascii')


def wide(b, a, z):
    if a + 4 <= z and b.startswith(WIDE, a):
        try:
            q, name = string(b, a)
        except (AssertionError, IndexError, struct.error, UnicodeError, ValueError):
            return
        if q <= z and all(x.isprintable() for x in name):
            return q, name


def heading(b, p, z):
    decl = literal(b, p)
    if decl:
        a, sel = decl
        if sel not in VALUE:
            return
    else:
        if p + 4 >= z:
            return
        a = p + 2
        sel, = struct.unpack_from('<H', b, p)
        if not 0x8000 <= sel < 0xffff:
            return
    if b[a:a + 2] != OBJECT:
        return
    key = wide(b, a + 2, z)
    if key is not None and 0 < len(key[1]) <= 240:
        return a, key[0], sel, key[1]


def child(b, p, z, known):
    row = literal(b, p)
    if row is None or row[1] != CHILD:
        return
    q = row[0]
    if b[q:q + 4] != OBJECT + b'\x02\0':
        return
    a = q + 4
    fields = []
    for index in range(2):
        item = heading(b, a, z)
        if item is None:
            return
        tag_end, name_end, selector, name = item
        if index == 0 and name == 'TurnFeatureCreationStyle' and known.get(selector) == 'word32':
            end, kind = name_end + 4, 'word32'
        elif index == 1 and name == 'TurnSectionPlanePosition':
            if b[name_end:name_end + 8] != struct.pack('<2I', 10, 10):
                return
            end, kind = name_end + 8, 'bytes8'
        else:
            return
        if end > z:
            return
        fields.append([a, tag_end, name_end, end, selector, kind, name])
        a = end
    return [p, q, q + 4, a, CHILD, 'child', fields]


def parse(b, a, z, n, known):
    results = []

    def walk(p, todo, types, rows):
        if len(results) > 1:
            return
        if todo == 0:
            if p == z:
                results.append((rows, types))
            return
        if p >= z:
            return
        nested = child(b, p, z, types)
        if nested:
            walk(nested[3], todo - 1, types, rows + [nested])
            return
        row = heading(b, p, z)
        if row is None:
            return
        q, r, sel, name = row
        inferred = VALUE.get(sel) if isinstance(sel, str) else types.get(sel)
        for kind in (inferred,) if inferred else ('word32', 'bytes8', 'CString'):
            if kind == 'CString':
                txt = wide(b, r, z)
                if txt is None:
                    continue
                e = txt[0]
            else:
                e = r + (4 if kind == 'word32' else 8)
                if e > z:
                    continue
            new_types = types if isinstance(sel, str) or inferred else {**types, sel: kind}
            walk(e, todo - 1, new_types, rows + [[p, q, r, e, sel, kind, name]])

    if 0 <= n <= 256:
        walk(a, n, known, [])
    return results


def archive(b):
    start = b.index(BODY) + len(BODY)
    wanted = set(TABLES) | {CHILD, NEXT}
    anchors = []
    for h in CANDIDATE.finditer(b, start):
        if len(h[3]) < h[2][0]:
            continue
        q = h.start() + 6 + h[2][0]
        k = b[h.start() + 6:q].decode('ascii')
        if k in wanted:
            anchors.append((h.start(), q, k))
        if k == NEXT:
            break
    if [r[2] for r in anchors if r[2] != CHILD] != [*TABLES, NEXT]:
        return None
    return [r for r in anchors if r[2] != CHILD]


def run(b, anchors, counts):
    known = {}
    rows = []
    for (a, p, k), (stop, _, _) in zip(anchors[1:], anchors[2:]):
        c = counts[k]
        c['candidates'] += 1
        if b[p:p + 2] != OBJECT or p + 4 > stop:
            continue
        n, = struct.unpack_from('<H', b, p + 2)
        x = p + 4
        z = stop
        if k == 'MWFeatSettings':
            u, _, v = struct.unpack_from('<3I', b, stop - 12)
            if u not in (0, 3) or v != 5:
                continue
            z = stop - 12
        witness = parse(b, x, z, n, known)
        if len(witness) != 1:
            c['ambiguous' if witness else 'unclosed'] += 1
            continue
        raw, new_known = witness[0]
        c['closed'] += 1
        c['bytesAfterTableClass'] += stop - p
        c['directRows'] += n
        c['shiftedEnd'] += sum(bool(parse(b, x, z + h, n, known)) for h in (-2, 2))
        c['wrongCount'] += sum(bool(parse(b, x, z, n + h, known)) for h in (-1, 1))
        known = new_known
        annotated = []
        for j, q, r, e, _, kind, name in raw:
            c[kind] += 1
            if kind == 'child':
                c['nestedRows'] += len(name)
                children = [[y, v, g, h, t] for y, v, g, h, _, t, _ in name]
                annotated.append([j, q, r, e, 'child', children])
                continue
            if kind == 'bytes8' and name == 'MaxFacetDevTarget':
                c['facetDeviationNamed'] += 1
                c['facetDeviationFinitePositive'] += math.isfinite(struct.unpack_from('<d', b, r)[0]) and struct.unpack_from('<d', b, r)[0] > 0
            annotated.append([j, q, r, e, kind, []])
        rows.append([k, a, p, x, z, stop, annotated])
    a, p, _ = anchors[0]
    doc_count = struct.unpack_from('<H', b, p + 2)[0]
    c = counts['MWDocSettings']
    c['headers'] += 1
    c['baseTag'] += b[p:p + 2] == OBJECT
    c['childCountMatches'] += doc_count == len(TABLES) - 1
    c['closedChildren'] += len(rows) == doc_count == len(TABLES) - 1
    return [a, p, p + 4], rows


def main(fixtures, maps, out):
    counts = defaultdict(Counter)
    rows = []
    total = Counter()
    for f in inputs(fixtures, maps):
        for s in f['streams']:
            if s['type'] != 'GSSLMachineWorks':
                continue
            total['streams'] += 1
            b = s['data']
            tags = archive(b)
            if tags is None:
                continue
            total['documentOrder'] += 1
            doc, tables = run(b, tags, counts)
            rows.append([f['sha'], s['id'], f['version'], doc, tables])
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byClass=counts, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
