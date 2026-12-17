"""EXP-493. Derive the short external-document tags from the declaring handles."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 188, 330)]
from arrays import inputs
from external_document_spans import EXTERNAL, read, simple_name
from references import tag


def main(root, maps):
    counts = Counter()
    codes = defaultdict(Counter)
    types = defaultdict(Counter)
    rows = []
    copies = {(d, i, a) for d, i, _, a, _, _, _, _ in
              json.loads(gzip.decompress((BASE/'EXP331/ranges.json.gz').read_bytes()))}
    for f in inputs(root, maps):
        counts['files'] += 1
        d, code = f['sha'], f['version']
        for stream in f['streams']:
            kind = stream['type']
            if kind not in ('Config-N', 'Config-N-ResolvedFeatures'):
                continue
            b, i = stream['data'], stream['id']
            if code < 4400 or EXTERNAL not in b:
                continue
            c = codes[code]
            local = {}
            for m in re.finditer(re.escape(EXTERNAL), b):
                a, p = m.span()
                try:
                    handles, texts, body, _, conf, z, _ = read(b, p, code)
                    roles = [tag(b, item[0], len(b))[1] for item in handles]
                except (AssertionError, ValueError, IndexError, struct.error, UnicodeError):
                    c['unreadDeclarations'] += 1
                    continue
                c['readDeclarations'] += 1
                if [r[2] for r in roles] != ['declaration', 'class']:
                    continue
                if roles[0][3] != 'moCStringHandle_c':
                    continue
                k = roles[1][3]
                if not 3 <= k <= 32761:
                    continue
                c['witnesses'] += 1
                c['pathAndNameAgree'] += simple_name(texts[0]) == simple_name(texts[1])
                ext, path, name = 0x8000 | (k-2), k+1, k+2
                expected = struct.pack('<3H', ext, path, name)
                for off in (-1, 1):
                    c['shiftedExternalClass'] += b.count(struct.pack('<3H', ext+off, path, name), z)
                    c['shiftedHandleIndices'] += b.count(struct.pack('<3H', ext, path+off, name+off), z)
                c['swappedHandles'] += b.count(struct.pack('<3H', ext, name, path), z)
                c['pathIndexUsedAsClass'] += b.count(struct.pack('<3H', path | 0x8000, path, name), z)
                for match in re.compile(re.escape(expected)).finditer(b, z):
                    u = match.start()
                    c['exactTagTriples'] += 1
                    try:
                        _, _, h, extra, conf_at, stop, _ = read(b, u+2, code)
                    except (AssertionError, ValueError, IndexError, struct.error, UnicodeError):
                        c['tagTriplesWithUnreadBody'] += 1
                        continue
                    assert h == u+6
                    same = b[h:stop] == b[body:z]
                    same_config = b[conf_at:stop] == b[conf:z]
                    c['fullMatches'] += 1
                    c['sameHeadingWord'] += b[h+3:h+7] == b[body+3:body+7]
                    c['sameBodyFields'] += same
                    c['sameConfiguration'] += same_config
                    c['bytes'] += stop-u
                    c['alreadyLocatedByCopies'] += (d, i, u) in copies
                    types[kind]['records'] += 1
                    types[kind]['bytes'] += stop-u
                    assert u not in local
                    local[u] = [d[:8], i, code, kind, u, stop, h, extra, conf_at,
                                a, z, [ext, path, name], [same, same_config]]
            c['streamsWithMatches'] += bool(local)
            lo = 0
            for a, item in sorted(local.items()):
                assert a >= lo
                lo = item[5]
                rows.append(item)
    for row in codes.values():
        counts.update(row)
    assert counts['fullMatches'] == len({(r[0],r[1],r[4]) for r in rows})
    print(json.dumps(dict(counts=counts, codes=codes, streams=types, ranges=sorted(rows)),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:3]))
