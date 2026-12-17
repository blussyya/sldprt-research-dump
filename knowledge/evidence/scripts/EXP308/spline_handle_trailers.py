"""EXP-308. Split the 86-byte prefix between spline handles and knots."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 184, 187)]
from arrays import arrays, inputs, u16
from later import PATTERN, extra
from splines import payload

DECLARED = [struct.pack('<HHH', 0xffff, 1, len(name)) + name
            for name in (b'cptsSplineList_c', b'modifSplineList_c')]


def main(root, maps, old_ranges, output):
    seen = defaultdict(set)
    for sha, i, a, k, j, start, z, *rest in json.loads(gzip.decompress(old_ranges.read_bytes())):
        if k == 'handles':
            seen[sha, i].add(z)
    counters = defaultdict(Counter)
    modes = Counter()
    relation = Counter()
    ranges = []
    for f in inputs(root, maps):
        sha, code = f['sha'], f['version']
        d = sha[:8]
        c = counters[code]
        for sf in f['streams']:
            if sf['type'] != 'Config-N-ResolvedFeatures':
                continue
            i, b = sf['id'], sf['data']
            ends = set(seen.get((d, i), []))
            for marker in DECLARED:
                for m in re.finditer(re.escape(marker), b):
                    _, p, ids, name, curve = payload(b, m.start() - 2, len(b), range(65536), False)
                    ends.add(p)
            for _, z, points, *_ in arrays(b, code):
                if b[z:z + 30] == bytes(30) or PATTERN.match(b, z + 20) is None:
                    continue
                try:
                    records = extra(b, z, code)
                except (AssertionError, IndexError, struct.error, ValueError):
                    continue
                if not records or records[0][1] != z + 12:
                    continue
                for j, (_, begin, end, point, flags, tag) in enumerate(records):
                    limit = records[j + 1][1] if j + 1 < len(records) else len(b)
                    try:
                        row = payload(b, end, limit, points, False)
                    except (AssertionError, IndexError, struct.error, ValueError):
                        c['additionalListRejected'] += 1
                        continue
                    if row is None:
                        continue
                    _, p, ids, cls, curve = row
                    if (ids[0], ids[-1]) == (u16(b, point), u16(b, point + 2)):
                        c['moreMatchedSketchSlots'] += p not in ends
                        ends.add(p)
            for a in sorted(ends):
                q = a + 86
                t = b[a:q]
                n = struct.unpack_from('<I', b, q)[0]
                left, right = struct.unpack_from('<2d', t, 8)
                c['prefixes'] += 1
                c['noKnots'] += n == 0
                c['twoMinus1000'] += left == right == -1000.0
                c['last48BytesAllZero'] += t[36:84] == bytes(48)
                tag = struct.unpack_from('<H', t, 84)[0]
                c['endsInOne'] += tag == 1
                c['endsInZero'] += tag == 0
                c['shiftedSentinels'] += sum(struct.unpack_from('<2d', b, a + 8 + k)
                                              == (-1000.0, -1000.0) for k in (-2, 2))
                sample = struct.unpack_from('<II', t) + struct.unpack_from('<III', t, 24)
                mode = None
                if n:
                    control = q + 4 + n * 8
                    max_ctrl = struct.unpack_from('<I', b, control)[0]
                    stop = control + 4 + max_ctrl * 24
                    mode = struct.unpack_from('<I', b, stop + 4)[0]
                selector = 0 if mode not in (None, 0, 0xffffffff) else 1
                c['tagMatchesFitParameterMode'] += selector == tag
                relation[(tag, str(mode))] += 1
                modes[(code, *sample, tag)] += 1
                ranges.append([sha, i, code, a, q, n, sample, tag, mode])
    total = Counter()
    for c in counters.values():
        total.update(c)
    raw = json.dumps(sorted(ranges), separators=(',', ':')).encode()
    output.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counters, layoutWords=sorted(modes.items()),
                          tagAndMode=sorted(relation.items()),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
