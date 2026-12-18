"""Read the four scoped names after each checked configured contour-edge header."""
import collections
import json
import re
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{i}') for i in (183, 203, 268)]
from arrays import inputs
from feature_nodes import string, xml
from topology_naming_rows import indexed_seconds

MARK = re.compile(rb'\xff{4}\xff\xfe\xff[\x01-\x28]')
ANCHOR = re.compile(bytes.fromhex('7dc39425ad49b254')*2)


def read(root, maps):
    groups = []
    seen = set()
    for f in inputs(root, maps):
        if f['sha'] in seen:
            continue
        seen.add(f['sha'])
        sketches = set()
        indexed = set()
        for s in f['streams']:
            if s['type'] in ('KeyWords', 'KeyWords__ZLB'):
                for e in xml(s):
                    if e.get('id') and e.get('Name'):
                        k = int(e.get('id'))
                        indexed.add((k, e.get('Name')))
                        if e.tag == 'Sketch':
                            sketches.add(k)

        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            if not MARK.search(b):
                continue
            try:
                seconds = indexed_seconds(b, f['version'], indexed)
            except (AssertionError, IndexError, ValueError):
                seconds = {}
            by = collections.defaultdict(list)
            for m in MARK.finditer(b):
                a = m.start()+4
                try:
                    z, config = string(b, a)
                except (AssertionError, IndexError, ValueError, UnicodeError):
                    continue
                if not config.isprintable() or z+36 > len(b):
                    continue
                hits = []
                for width in (8, 12, 16, 20):
                    o = z+width
                    k, second, key = struct.unpack_from('<3I', b, o)
                    if k in sketches and 810000000 <= second < 2000000000 and key < 10000:
                        hits.append((width, k, second, key))
                if not hits:
                    continue
                assert len(hits) == 1
                width, k, second, key = hits[0]
                o = z+width
                assert len(config.encode('utf-16le')) == z-a-4
                row = dict(text=a, textEnd=z, field=o, width=width, key=key, second=second,
                           gapAllZero=b[z:o] == bytes(width), generic=config in ('Standard', 'Default'),
                           exactIndexedSecond=second in seconds.get(k, ()))
                by[k].append((row, config))

            for k, scopes in by.items():
                assert len(scopes) % 4 == 0
                after = 0
                for j in range(0, len(scopes), 4):
                    quad = scopes[j:j+4]
                    R = [row for row, _ in quad]
                    a = R[0]['text']
                    assert R[0]['key'] == 0 and len({r['second'] for r in R}) == 1
                    assert len({config for _,config in quad}) == 1
                    assert all(b[r['field']+12:r['field']+16] == bytes(4) for r in R[1:])
                    neg = 0
                    for r in R:
                        for shift in (-4, -2, 2, 4):
                            k0, sec = struct.unpack_from('<2I', b, r['field']+shift)
                            neg += k0 in sketches and 810000000 <= sec < 2000000000
                    headers = []
                    for m in ANCHOR.finditer(b, max(20, a-420, after+20), a-5):
                        p = m.start()-20
                        if struct.unpack_from('<3I', b, p) == (1,0,5) and b[p+36:p+38] == bytes(2):
                            headers.append(p)
                    assert headers, (f['sha'][:8], s['id'], k, a, after)
                    header = max(headers)
                    code = f['version']
                    expect_width = {9000:40, 10000:44, 12000:44, 13000:48, 14000:49, 16000:49, 18000:49}[code]
                    if a-header-38 != expect_width:
                        assert b'moSimpleSurfIdRep_c' in b[header+38:a], (f['sha'][:8], s['id'], k, a, headers)
                    groups.append(dict(file=f['sha'], stream=s['id'], code=f['version'], sketch=k,
                                       header=header, earlierHeaders=headers[:-1], rows=R, shiftedMatches=neg))
                    after = R[-1]['field']+16

    return sorted(groups, key=lambda q: (q['file'], q['stream'], q['header']))


if __name__ == '__main__':
    print(json.dumps(read(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
