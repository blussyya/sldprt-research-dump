"""EXP-185. Test each bit of the sketch attribute word against point use."""
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/'EXP183'), str(BASE/'EXP184')]
from arrays import arrays, inputs, u16, u32
from later import extra

stats = Counter()
by_code = defaultdict(Counter)
groups = defaultdict(Counter)
test = defaultdict(Counter)
surplus = []
maxima = Counter()


def gather(b, z, code, lines, arcs):
    more = extra(b, z, code) if b[z:z+30] != bytes(30) else []
    # In 4803f393 the last 12 bytes close the 104-byte ellipse candidate.
    fourth = 'ellipse' if more and more[0][1] == z+4 else 'later'
    entities = []
    for label, rows in [('line', lines), ('arc', arcs), (fourth, more)]:
        for h, (_, start, end, data, tail, _) in enumerate(rows):
            left, right = struct.unpack_from('<HH', b, data)
            centre = u16(b, end) if label in ('ellipse', 'arc') else None
            entities.append((label, h, u32(b, tail), left, right, centre, end))
    return entities


def counterexample(points, entities, bit):
    mask = 0 if bit < 0 else 1 << bit
    centres = Counter()
    for kind, h, word, l, r, centre, end in entities:
        if word & mask:
            continue
        if max(l, r, centre or 0) >= len(points):
            test[bit]['outside'] += 1
        if centre is not None:
            centres[centre] += 1
    for i, (_, _, n, _, _) in enumerate(points):
        test[bit]['centreMiss'] += centres[i] != n


def axes(b, points, l, r, centre, end):
    idx = struct.unpack_from('<4H', b, end+2)
    p, q, opposite_p, opposite_q = [points[i][0] for i in idx]
    c = points[centre][0]
    for a, other in ((p, opposite_p), (q, opposite_q)):
        midpoint = [(u+v)/2 for u, v in zip(a, other)]
        assert math.dist(c, midpoint) <= 1e-9
    dot = sum((u-w)*(v-w) for u, v, w in zip(p, q, c))
    assert abs(dot)/(math.dist(p, c)*math.dist(q, c)) <= 1e-9
    for i in (l, r):
        assert min(math.dist(points[i][0], points[j][0]) for j in idx) <= 1e-9
    stats['axesChecked'] += 1


def check(b, code, stream, row):
    a, z, pts, lines, arcs, _ = row
    points = [(struct.unpack_from('<dd', b, p+2), u32(b, t), u16(b, e-42),
               u16(b, p+20), hs) for _, _, e, p, t, hs in pts]
    entities = gather(b, z, code, lines, arcs)
    for bit in range(-1, 32):
        counterexample(points, entities, bit)
    use = Counter()
    renumbered = defaultdict(set)
    lookup = defaultdict(set)
    compact = Counter()
    more = []
    by_code[code]['arrays'] += 1
    for kind, h, word, l, r, centre, end in entities:
        low = word & 1
        group = groups[kind]
        group['set' if low else 'clear'] += 1
        by_code[code]['set' if low else 'clear'] += 1
        if max(l, r, centre or 0) >= len(points):
            assert low
            group['outside'] += 1
            continue
        if kind == 'arc' and l != r:
            c = points[centre][0]
            delta = abs(math.dist(c, points[l][0])-math.dist(c, points[r][0]))
            maxima['setMetres' if low else 'clearMetres'] = max(
                maxima['setMetres' if low else 'clearMetres'], delta)
            group[('set' if low else 'clear')+('Equal' if delta <= 1e-9 else 'Different')] += 1
        if low:
            continue
        if kind == 'ellipse':
            axes(b, points, l, r, centre, end)
        for i in (l, r):
            lookup[i].add(h)
            renumbered[i].add(compact[kind])
            assert not points[i][1] & 1
            use[i] += 1
        if centre is not None:
            assert not points[centre][1] & 1
            use[centre] += 1
        compact[kind] += 1
    for i, (_, word, n, uses, handles) in enumerate(points):
        stats['points'] += 1
        stats['setPoints'] += word & 1
        stats['centrePoints'] += n != 0
        for h in handles:
            assert h in lookup[i]
            stats['handles'] += 1
            stats['compactMiss'] += h not in renumbered[i]
        assert uses >= use[i]
        if uses != use[i]:
            more.append([i, uses, use[i]])
            stats['excessUse'] += 1
    if more:
        surplus.append([*stream, a, more])


def main(root, maps):
    for f in inputs(root, maps):
        code = f['version']
        for s in f['streams']:
            if s['type'] == 'Config-N-ResolvedFeatures':
                b = s['data']
                for row in arrays(b, code):
                    check(b, code, (f['sha'][:8], s['id']), row)
    assert not test[0]['outside'] and not test[0]['centreMiss']
    assert stats['handles'] == 11310
    controls = {str(bit): dict(outside=values['outside'], centreMiss=values['centreMiss'])
                for bit, values in test.items()}
    print(json.dumps(dict(stats=stats, byCode=by_code, groups=groups, maxima=maxima,
                          tests=controls, excess=surplus), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
