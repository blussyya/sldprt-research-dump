from collections import Counter
import json
import math
import re
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP183'))
from arrays import inputs

MARK = bytes.fromhex('ffffffffffffffff000080bf')
SENTINELS = struct.pack('<2d', 1e100, 1e100)
COUNTS = {7000: (52, 10), 18000: (4, 1)}
SELECTED = {('300f9732', 24), ('300f9732', 38), ('c613782b', 12),
            ('c613782b', 18), ('c613782b', 24), ('c613782b', 30)}
scope = {(r[0], r[1]): r for r in json.load(open(sys.argv[3]))['rows']
         if (r[0], r[1]) in SELECTED}
assert set(scope) == SELECTED
out = []
counts = Counter({'samePairAtShift': 0})


def gap_at(b, at, code):
    ep = at + (64 if code == 7000 else 72)
    one = at + 56
    if struct.unpack_from('<d', b, one)[0] != 1:
        return None
    if struct.unpack_from('<d', b, ep + 8)[0] != -1:
        return None
    return ep


def linked_at(b, at, end, code, pts):
    if code == 7000:
        if end is None:
            return None
        ep = end - 20
        t = struct.unpack_from('<H', b, at + 95)[0]
        head = struct.unpack_from('<III', b, at + 97)
        if not (0x8000 <= t < 0xffff and head == (1, 0, 4) and
                b[at + 117:at + 133] == SENTINELS and b[at + 133:at + 135] == bytes(2)):
            return None
        return ep, []
    good = []
    for offset in (506, 577):
        ep = at + offset
        u, v, w, x = struct.unpack_from('<4H', b, ep)
        if not (0 <= u < v < len(pts) and v == u + 1 and w == x == 0):
            continue
        first = ep - 103
        tag = struct.unpack_from('<H', b, first - 2)[0]
        if not (0x8000 <= tag < 0xffff and b[first - 2:first] == b[first + 24:first + 26]):
            continue
        second = first + 26
        a, q = (struct.unpack_from('<3d', b, j) for j in (first, second))
        if math.dist(a, pts[u]) <= 1e-9 and math.dist(q, pts[v]) <= 1e-9:
            exact = sum(b[j:j + 24] == struct.pack('<3d', *p)
                        for j, p in ((first, pts[u]), (second, pts[v])))
            good.append((ep, [first, second, exact]))
    return good[0] if len(good) == 1 else None


for f in inputs(*map(Path, sys.argv[1:3])):
    digest, code = f['sha'][:8], f['version']
    for s in f['streams']:
        i, b = s['id'], s['data']
        row = scope.pop((digest, i), None)
        if row is None:
            continue
        _, _, saved, name, owner, _, z, pt_list = row
        assert saved == code and s['name'] == name
        _, n, header, count, flag, points = pt_list
        assert (n, count) == COUNTS[code]
        assert struct.unpack_from('<HI', b, header) == (count, flag)
        hit = [header + m.start() - 13 for m in re.finditer(re.escape(MARK), b[header:z])]
        assert len(hit) >= count
        positions = [p[-1] for p in points]
        records = []
        proofs = []
        for seq, at in enumerate(hit[:count], 1):
            number, ordinal = struct.unpack_from('<II', b, at)
            assert ordinal == seq
            end = hit[seq] if seq < count else None
            ep = gap_at(b, at, code)
            copies = []
            if ep is not None:
                kind = 'line'
                assert end is None or ep + 20 == end
            else:
                kind = 'linked'
                ep, copies = linked_at(b, at, end, code, positions)
            u, v, w, x = struct.unpack_from('<4H', b, ep)
            assert u + 1 == v < n
            if kind == 'linked':
                assert w == x == 0
            for offset in (-2, 2):
                counts['samePairAtShift'] += (u, v) == struct.unpack_from('<2H', b, ep + offset)
            records.append([ep, number, ordinal, u, v, [positions[u], positions[v]]])
            proofs.append([at, end, ep, kind, ordinal, copies])
            counts[str(code) + '.' + kind] += 1
            counts['exactInlineCopies'] += copies[2] if copies else 0
        out.append([digest, i, code, owner, name, header, records, proofs])
assert not scope and counts['samePairAtShift'] == 0
print(json.dumps(dict(rows=sorted(out), counts=counts), indent=2, sort_keys=True))
