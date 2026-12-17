"""EXP-301. Check counts and property starts inside the component record."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203)]
from feature_nodes import inputs
from manager import string, u32

COMPONENT = bytes.fromhex('ffff01001100') + b'moUnitComponent_c'
CURVATURE = bytes.fromhex('ffff01001300') + b'gcCurvatureObject_c'
WIDE = bytes.fromhex('fffeff')
ROW = struct.pack('<I', 1)


def prefix(b, at, stop):
    p = at + 4
    if p + 20 > stop or u32(b, p + 4) > 16 or not b.startswith(WIDE, p + 12):
        return
    if not b.startswith(ROW, at):
        return
    try:
        q, first = string(b, p + 12)
        if not b.startswith(WIDE, q):
            return
        z, second = string(b, q)
        if z + 32 > stop:
            return
        vals = struct.unpack_from('<4d', b, z)
    except (AssertionError, IndexError, UnicodeError, struct.error, ValueError):
        return
    if not (vals[0] == 1.0 and all(-1 <= v <= 1 for v in vals[1:])):
        return
    return [at, p, p + 12, q, z, z + 32, bool(first), bool(second)]


def main(root, maps, dest):
    by_code = defaultdict(Counter)
    rejected = []
    ranges = []
    for f in inputs(root, maps):
        sha, code = f['sha'], f['version']
        c = by_code[code]
        for s in f['streams']:
            if s['type'] != 'Config-N':
                continue
            b = s['data']
            at = b.find(COMPONENT)
            if at < 0:
                continue
            a = at + len(COMPONENT)
            end = b.find(CURVATURE, a)
            if a + 7 > len(b) or end < 0:
                c['noBoundary'] += 1
                continue
            n = u32(b, a + 3)
            if n > (end - a - 7) // 56:
                c['noCount'] += 1
                continue
            c['lists'] += 1
            c['standardPrefix'] += b[a:a + 3] == bytes.fromhex('020000')
            if n == 0:
                exact = end - a == 12 and b[a + 3:end] == bytes(9)
                c['zeroCountLists'] += 1
                c['zeroCountAnd12Bytes'] += exact
                if exact:
                    ranges.append([sha, s['id'], code, at, a, end, n, []])
                else:
                    rejected.append([sha[:8], s['id'], code, n, end - a])
                continue
            rows = []
            for m in re.finditer(ROW, b[a + 7:end]):
                p = a + 7 + m.start()
                v = prefix(b, p, end)
                if v:
                    rows.append(v)
            c['nonzeroCountLists'] += 1
            c['rowCountsSum'] += n
            c['candidateStarts'] += len(rows)
            c['exactRowCounts'] += len(rows) == n
            c['firstAt11'] += len(rows) > 0 and rows[0][1] == a + 11
            if len(rows) != n or rows[0][1] != a + 11:
                rejected.append([sha[:8], s['id'], code, n, len(rows)])
                continue
            c['listBytesWithPositiveCount'] += end - a
            c['checkedPrefixBytes'] += sum(r[5] - r[0] for r in rows)
            c['firstStringsNonempty'] += sum(r[6] for r in rows)
            c['secondStringsNonempty'] += sum(r[7] for r in rows)
            c['shiftedStarts'] += sum(prefix(b, r[0] + k, end) is not None
                                      for r in rows for k in (-2, 2))
            ranges.append([sha, s['id'], code, at, a, end, n, rows])
    totals = Counter()
    for c in by_code.values():
        totals.update(c)
    raw = json.dumps(sorted(ranges), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=totals, byCode=by_code, unclosed=sorted(rejected),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
