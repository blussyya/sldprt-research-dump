"""EXP-312. Check component widths against declared vertex references."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 302)]
from feature_nodes import inputs
from component_face_spans import SENTINELS, width

WRAPPER = bytes.fromhex('ffff01000e00') + b'moCompVertex_c'
VERTEX = bytes.fromhex('ffff01000d00') + b'moVertexRef_c'


def prefix(b, p):
    return (p + 38 <= len(b) and b[p:p + 8] == bytes.fromhex('ffffffffffffffff')
            and b[p + 20:p + 36] == SENTINELS
            and b[p + 36:p + 38] == bytes(2))


def check(b, a):
    return b.startswith(VERTEX, a) and prefix(b, a + len(VERTEX))


def main(root, maps, dest):
    by = defaultdict(Counter)
    kinds = Counter()
    rejected = []
    records = []
    for f in inputs(root, maps):
        digest, code = f['sha'], f['version']
        for s in f['streams']:
            family = s['type']
            if family not in ('Config-N', 'Config-N-ResolvedFeatures'):
                continue
            b = s['data']
            c = by[(family, code)]
            for m in re.finditer(WRAPPER, b):
                a = m.end()
                start = a + 2
                z = start + width(code)
                c['wrappers'] += 1
                if z + 3 > len(b):
                    rejected.append([digest[:8], s['id'], code, m.start(), z + 1, 'truncated'])
                    continue
                tag = struct.unpack_from('<H', b, a)[0]
                if tag < 0x8000 or tag == 0xffff or b[start:start + 2] != b'\x02\x00':
                    reason = 'component'
                elif b[z] != 0:
                    reason = 'byte before vertex tag'
                elif not b.startswith(VERTEX, z + 1):
                    reason = 'nonliteral vertex tag'
                    if prefix(b, z + 3):
                        c['shortPrefixMatches'] += 1
                elif not check(b, z + 1):
                    reason = 'vertex prefix'
                else:
                    reason = None
                if reason is not None:
                    rejected.append([digest[:8], s['id'], code, m.start(), z + 1, reason])
                    continue
                p = z + 1 + len(VERTEX)
                value = struct.unpack_from('<I', b, p + 8)[0]
                c['accepted'] += 1
                c['checkedBytes'] += p + 38 - m.start()
                c['shorterByTwoAccepted'] += check(b, z - 1)
                c['longerByTwoAccepted'] += check(b, z + 3)
                kinds[value] += 1
                records.append([digest, s['id'], code, m.start(), a, start, z, p, p + 38, value])
    total = Counter()
    for c in by.values():
        total.update(c)
    raw = json.dumps(sorted(records), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byStreamAndCode=[[k, c] for k, c in sorted(by.items()) if c],
                          thirdWords=kinds, rejected=sorted(rejected),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
