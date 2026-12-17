"""EXP-330. Read declared external document paths and configuration strings."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (188, 191, 203)]
from feature_nodes import inputs, xml
from manager import string
from references import tag

WIDE = bytes.fromhex('fffeff')


def declaration(name):
    n = name.encode()
    return struct.pack('<3H', 65535, 1, len(n)) + n


EXTERNAL = declaration('moExtObject_c')
PARENT = declaration('moFR_c')


def read_string(b, p):
    if b[p:p + 3] != WIDE:
        raise ValueError('wide marker')
    return string(b, p)


def counts_for(code):
    if code < 4400:
        raise ValueError('save code')
    count = 0 if code <= 8000 else 1 if code == 9000 else 2 if code <= 12000 else 3
    return count, 18 if code >= 14000 else 17


def read(b, start, code):
    p = start
    handles, values = [], []
    for _ in range(2):
        q, role = tag(b, p, len(b))
        handles.append([p, q])
        if role[2] == 'declaration' and role[3] != 'moCStringHandle_c':
            raise ValueError('not a string handle')
        p = q
        if role[2] not in ('reference', 'wideReference'):
            p, text = read_string(b, p)
            handles[-1].append(p)
            values.append(text)
    flag, zero, _ = struct.unpack_from('<BHI', b, p)
    if flag not in (2, 3) or zero != 0:
        raise ValueError('flag')
    header = p
    p += 7
    inline = []
    n, gap = counts_for(code)
    for _ in range(n):
        q, _ = read_string(b, p)
        inline.append([p, q])
        p = q
    c = p + gap
    z, label = read_string(b, c)
    return handles, values, header, inline, c, z, label


def simple_name(t):
    return t.replace('\\', '/').rsplit('/', 1)[-1].casefold().removesuffix('.sldprt')


def main(root, maps, dest):
    counts = defaultdict(Counter)
    rows, skipped = [], []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        streams = {s['type']: s for s in f['streams']}
        ks = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        ids = {int(x.get('id')) for x in xml(ks) if x.get('id')}
        c = counts[code]
        for s in f['streams']:
            if s['type'] not in ('Config-N', 'Config-N-ResolvedFeatures'):
                continue
            b = s['data']
            for m in re.finditer(re.escape(EXTERNAL), b):
                c['literalTags'] += 1
                a = m.end()
                try:
                    handles, values, body, extra, z, stop, label = read(b, a, code)
                except (AssertionError, IndexError, UnicodeError, ValueError, struct.error):
                    skipped.append([d[:8], s['id'], code, m.start()])
                    continue
                c['readConfigurationStrings'] += 1
                c['emptyConfigurationStrings'] += not label
                c['checkedBytes'] += stop - m.start()
                c['twoInlineHandleStrings'] += len(values) == 2
                if len(values) == 2:
                    c['pathEndsInPartSuffix'] += values[0].casefold().endswith('.sldprt')
                    c['documentSameAsPathBasename'] += simple_name(values[0]) == simple_name(values[1])
                c['shiftedConfigurationMarker'] += sum(b[z + j:z + j + 3] == WIDE for j in (-2, 2))
                if b[m.start() - len(PARENT):m.start()] == PARENT:
                    c['declaredFeatureLinkParents'] += 1
                    c['followingKnownFeatureId'] += (
                        stop + 16 <= len(b) and struct.unpack_from('<I', b, stop + 12)[0] in ids)
                rows.append([d, s['id'], code, m.start(), a, handles, body, extra, z, stop])
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, rejected=sorted(skipped),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
