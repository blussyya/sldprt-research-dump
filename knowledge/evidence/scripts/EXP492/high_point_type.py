"""EXP-492. Check counted sketches containing a type-94 point."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 184, 185, 187, 192, 307)]
from arrays import CLASS, arrays, inputs, u16, u32
from flags import gather
from later import extra
from spline_native_checks import ends
from splines import payload
from virtual import point_segment_options, proof, walk

MARKED_KIND = 94


def read_points(b, options, p, n):
    rows = []
    marked = []
    for j in range(n):
        choices = [r for r in options.get(p, []) if r[0] in ('p', 'x')
                   and (u16(b, r[3]) < 50 or u16(b, r[3]) == MARKED_KIND)]
        if len(choices) != 1:
            return
        row, = choices
        if u16(b, row[3]) == MARKED_KIND:
            marked.append(j)
        rows.append(row)
        p = row[2]
    return p, rows, marked


def check_counts(b, code, row):
    p, z, points, lines, arcs, _ = row
    base_uses = Counter()
    extra_uses = Counter()
    marks = []
    entities = gather(b, z, code, lines, arcs)
    for kind, ordinal, flags, u, v, centre, stop in entities:
        if flags & 1:
            continue
        base_uses.update((u, v))
        if centre is not None:
            base_uses[centre] += 1
        if kind == 'ellipse':
            extra_uses.update(struct.unpack_from('<4H', b, stop+2))
    if any(kind == 'later' for kind, *_ in entities):
        other = extra(b, z, code)
        for j, (_, a, stop, coords, flags, _) in enumerate(other):
            limit = other[j+1][1] if j+1 < len(other) else len(b)
            spline = payload(b, stop, limit, points, False)
            if spline is None:
                assert u32(b, flags) & 1
                marks.append([a, stop, 'flaggedNull', None, None])
                continue
            _, q, handles, name, geom = spline
            u, v = struct.unpack_from('<HH', b, coords)
            assert [u, v] == [handles[0], handles[-1]]
            if not u32(b, flags) & 1:
                extra_uses.update(handles[1:-1])
            assert geom is not None
            start, end = ends(geom)
            target = [(*struct.unpack_from('<dd', b, points[k][3]+2), 0.) for k in (u, v)]
            err = max(math.dist(x, y) for x, y in zip((start, end), target))
            wrong = max(math.dist(x, y) for x, y in zip((start, end), target[::-1]))
            assert err <= 1e-9
            marks.append([a, stop, name, err, wrong])
    by_point = [[u16(b, r[3]+20), base_uses[j], extra_uses[j]] for j, r in enumerate(points)]
    assert all(saved == ordinary+interior for saved, ordinary, interior in by_point)
    assert max(base_uses, default=0) < len(points) and max(extra_uses, default=0) < len(points)
    return by_point, marks


def read_candidate(b, code, known_tags, opts, p):
    a = p-4
    if a < 2 or u16(b, a+2):
        return []
    tag = u16(b, a-2)
    literal = b[a-len(CLASS):a] == CLASS
    if not literal and tag not in known_tags:
        return []
    n = u16(b, a)
    if not 1 <= n <= 8000:
        return []
    block = read_points(b, opts, p, n)
    if not block:
        return []
    q, points, marked = block
    if not marked or q+6 >= len(b) or u16(b, q) > 5000:
        return []
    candidates = []
    for r, lines in walk(b, opts, q+6, u16(b, q), 'line'):
        if r+12 >= len(b) or b[r:r+6] != bytes(6) or u16(b, r+6) > 5000:
            continue
        for z, arcs in walk(b, opts, r+12, u16(b, r+6), 'arc'):
            row = (a, z, points, lines, arcs, literal)
            if proof(b, code, row) is None:
                continue
            try:
                uses, later = check_counts(b, code, row)
            except (AssertionError, ValueError, IndexError, struct.error, UnicodeError):
                continue
            candidates.append((row, marked, uses, later))
    return candidates


def main(root, maps):
    g = Counter()
    rows = []
    for f in inputs(root, maps):
        d, code = f['sha'][:8], f['version']
        g['files'] += 1
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            g['featureArchives'] += 1
            opts = point_segment_options(b, code)
            marked = {p for p, rr in opts.items() if any(
                r[0] in ('p', 'x') and u16(b, r[3]) == MARKED_KIND for r in rr)}
            if not marked:
                continue
            g['archivesWithTypeCandidate'] += 1
            g['pointTypeCandidates'] += len(marked)
            tags = {u16(b, x[0]-2) for x in arrays(b, code) if not x[-1]}
            for p in sorted(opts):
                if not any(p <= m < p+8000*8192 for m in marked):
                    continue
                candidates = read_candidate(b, code, tags, opts, p)
                if len(candidates) != 1:
                    g['ambiguousArrays'] += len(candidates) > 1
                    continue
                (a, z, points, lines, arcs, _), which, uses, later = candidates[0]
                g['verifiedArrays'] += 1
                g['verifiedPoints'] += len(points)
                g['type94Points'] += len(which)
                g['type94PointsWithNoLocalUses'] += sum(uses[j] == [0,0,0] for j in which)
                g['type94PointsWithInlineHandles'] += sum(bool(points[j][-1]) for j in which)
                g['type94PointsWithFlagBit0'] += sum(bool(u32(b,points[j][4])&1) for j in which)
                g['type94PointsWithNullRawId'] += sum(u32(b,points[j][1]+6)==0xffffffff for j in which)
                g['type94PointsWithZeroXY'] += sum(struct.unpack_from('<dd',b,points[j][3]+2)==(0.,0.) for j in which)
                g['lines'] += len(lines)
                g['arcs'] += len(arcs)
                g['laterRecords'] += len(later)
                g['flaggedNullData'] += sum(x[2] == 'flaggedNull' for x in later)
                g['usesAgreeWithoutInterior'] += sum(x == y for x, y, _ in uses)
                g['usesAgreeWithInterior'] += len(uses)
                rows.append([d, s['id'], code, a, z,
                             [[j, points[j][1], points[j][3], uses[j]] for j in which],
                             len(points), len(lines), len(arcs), uses, later])
    print(json.dumps(dict(counts=g, data=sorted(rows)), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:3]))
