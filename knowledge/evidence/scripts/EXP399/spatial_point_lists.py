"""EXP-399. Read counted spatial point lists in the older sketch archive."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP183'))
from arrays import inputs, u16, u32

MARK = b'\xff' * 8 + bytes.fromhex('000080bf')
ONE = bytes.fromhex('000000000000f03f')
MINUS_TWO = bytes.fromhex('feffffff')


def point(data, p):
    if p < 0 or p + 158 > len(data) or not data.startswith(MARK, p + 31):
        return None
    if not data.startswith(ONE, p + 74) or u16(data, p + 82) != 14:
        return None
    xyz = struct.unpack_from('<3d', data, p + 84)
    if not all(math.isfinite(n) and abs(n) < 1000 for n in xyz):
        return None
    q = p + 112
    spans = []
    for _ in range(2):
        if q + 12 > len(data):
            return None
        a = q
        tag = u16(data, q)
        if tag == 0:
            q += 2
            slot = None
        elif 0x8000 <= tag < 0xffff and data[q + 4:q + 12] == b'\xff' * 4 + bytes(4):
            slot = u16(data, q + 2)
            q += 12
        else:
            return None
        spans.append([a, q, slot])
    if not data.startswith(MINUS_TWO, q + 2):
        return None
    end = p + 158 + sum(z - a - 2 for a, z, _ in spans)
    if end > len(data):
        return None
    return [p, end, u32(data, p + 22), u16(data, p + 108), u16(data,p + 110),
            spans, q, not any(xyz)]


def main(fixtures, maps, out):
    counts = defaultdict(Counter)
    rows = []
    for f in inputs(fixtures, maps):
        code = f['version']
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            data = s['data']
            hits = [m.start() - 31 for m in re.finditer(re.escape(MARK), data)]
            c = counts[code]
            opts = {p:r for p in hits if (r := point(data,p)) is not None}
            c['pointShapes'] += len(opts)
            last = -1
            for a in sorted(opts):
                if a < last or a + 16 > len(data):
                    continue
                tag = u16(data, a + 10)
                n = u32(data, a + 12)
                if not 0x8000 <= tag < 0xffff or not 2 <= n <= 10000:
                    continue
                p, seq = a, []
                for _ in range(n):
                    r = opts.get(p)
                    if r is None:
                        break
                    seq.append(r)
                    p = r[1]
                ids = [q[2] for q in seq if q[2] != 0xffffffff]
                if len(seq) != n or sorted(ids) != list(range(1, len(ids) + 1)):
                    c['rejectedLists'] += 1
                    continue
                c['lists'] += 1
                c['points'] += n
                c['minusOneNumbers'] += n - len(ids)
                c['outOfOrderLists'] += ids != sorted(ids)
                c['minusOneAtZero'] += sum(x[2] == 0xffffffff and x[-1] for x in seq)
                c['flagsAtZeroPosition'] += sum(x[2] != 0xffffffff and x[-1] for x in seq)
                c['shiftedCountMatches'] += sum(u32(data,a + 12 + k) == n for k in (-2,2))
                c['availableStoredSlots'] += sum(slot is not None for q in seq for _, _, slot in q[5])
                c['countExceedsStoredSlots'] += sum(q[4] > sum(x[2] is not None for x in q[5]) for q in seq)
                c['width158'] += sum(q[1] - q[0] == 158 for q in seq)
                c['width168'] += sum(q[1] - q[0] == 168 for q in seq)
                c['width178'] += sum(q[1] - q[0] == 178 for q in seq)
                rows.append([f['sha'],s['id'],code,a + 10,p,seq])
                last = p
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    total = Counter()
    for c in counts.values():
        total.update(c)
    print(json.dumps(dict(totals=total,byCode={c:r for c,r in counts.items() if any(r.values())},
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
