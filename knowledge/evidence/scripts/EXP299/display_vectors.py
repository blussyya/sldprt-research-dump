"""EXP-299. Read the two endpoint triples of saved display lines."""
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
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203)]
from feature_nodes import inputs
from manager import string, u32

MARK = bytes.fromhex('fffeff')
SENTINEL = bytes.fromhex('000080bfffffffff')


def styles(b):
    for m in re.finditer(MARK, b):
        a = m.start()
        if a < 26 or a + 4 > len(b) or u32(b, a - 22) != 12:
            continue
        if b[a - 12:a - 4] != SENTINEL:
            continue
        try:
            z, name = string(b, a)
        except (AssertionError, IndexError, UnicodeError, struct.error):
            continue
        if u32(b, a - 26) != z - a + 54 or z + 8 > len(b):
            continue
        yield a - 26, a, z, name


def drawing_rectangle(rows):
    if len(rows) < 6:
        return False
    if [r[-2] for r in rows[:6]] != ['CONTINUOUS'] * 4 + ['CHAIN'] * 2:
        return False
    if any(r[3] != n[0] for r, n in zip(rows, rows[1:6])):
        return False
    edges = [r[-1] for r in rows[:4]]
    points = Counter(p for edge in edges for p in edge)
    if len(points) != 4 or set(points.values()) != {2}:
        return False
    return (
        all(len({a, b}) == 2 for a, b in edges)
        and set(p for row in rows[4:6] for p in row[-1]) == set(points)
        and not any(set(row[-1]) == set(e) for e in edges for row in rows[4:6])
        and any(all(p[axis] == 0 for p in points) for axis in range(3))
    )


def main(root, maps, dest):
    counts = defaultdict(Counter)
    variants = Counter()
    saved = []
    shapes = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        c['parts'] += 1
        for s in f['streams']:
            if s['type'] != 'DisplayLists':
                continue
            b = s['data']
            entries = list(styles(b))
            starts = {r[0] for r in entries}
            pts = set()
            lines = []
            for header, key, z, name in entries:
                n, kind = struct.unpack_from('<II', b, z)
                variants[f'{n},{kind}'] += 1
                c['styledObjects'] += 1
                if (n, kind) != (80, 4) or z + 57 > len(b):
                    continue
                values = struct.unpack_from('<6d', b, z + 8)
                if not all(math.isfinite(x) and abs(x) < 1e4 for x in values):
                    continue
                a, e = tuple(values[:3]), tuple(values[3:])
                end = z + 57
                c['lines'] += 1
                c['lineBytes'] += end - header
                c['zeroLastByte'] += b[end - 1] == 0
                c['endpointReuse'] += (a in pts) + (e in pts)
                c['endpointCount'] += 2
                c['nextStyleAtEnd'] += end in starts
                c['nextStyleAtShift'] += (end - 1 in starts) + (end + 1 in starts)
                pts.update((a, e))
                lines.append((header, key, z, end, name, (a, e)))
                saved.append([d, s['id'], code, header, key, z, end])
            c['streamsWithLines'] += bool(lines)
            for j in range(len(lines) - 5):
                if drawing_rectangle(lines[j:j + 6]):
                    c['fourSideTwoDiagonalRuns'] += 1
                    shapes.append([d[:8], s['id'], lines[j][0], lines[j + 5][3]])
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(saved), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, headerKinds=variants,
                          rectangleRuns=shapes, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
