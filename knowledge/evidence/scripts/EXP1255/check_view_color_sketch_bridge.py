"""Read Config-N from the last model view to the first annotation-view list."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import struct
import sys

S = Path(__file__).resolve().parent.parent
if not (S / 'EXP237').exists():
    S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S / f'EXP{n}') for n in (237, 327, 329)]
from annotation_views import A, MARK, V, group, inputs, standard_views, trailer
from repeated_appearances import prefix, wide

COLOR = b'\xff\xff\x00\x00\x10\x00moFeatColorTab_c'
SKETCH = b'\xff\xff\x01\x00\x12\x00moSketchBlockMgr_c'
LIST = b'\xff\xff\x01\x00\x08\x00suObList'
BRIDGE = struct.pack('<BII', 0, 50, 108)
OLD_SUFFIX = {5000: 12, 6000: 16, 7000: 16, 8000: 16,
              9000: 16, 10000: 20, 11000: 24, 12000: 24, 13000: 24}
MANAGER_WIDTH = {3400: 147, 3800: 141, 4100: 149, 4400: 149,
                 4700: 159, 5000: 159, 6000: 163, 7000: 163,
                 8000: 163, 9000: 163, 10000: 171, 11000: 175,
                 12000: 175, 13000: 175, 14000: 175, 15000: 175,
                 16000: 175, 17000: 175, 18000: 175, 19000: 175}
SHIFTS = (-4, -2, 2, 4)


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def read_color(b, q, code, limit, n_override=None):
    n = u32(b, q) if n_override is None else n_override
    if not 0 <= n <= 512:
        raise ValueError('color row count')
    a = q + 4
    rows = []
    for _ in range(n):
        marks = []

        def string(p):
            w = wide(b, p, limit)
            if w is None or w[1] and not w[1].isprintable():
                raise ValueError('color CString')
            marks.append([p, w[0], len(w[1])])
            return w[0]

        result = prefix(b, a + 12)
        if result is None:
            raise ValueError('appearance prefix')
        h = string(string(a + 12)) + 32
        assert h == result[-1]
        p = string(h + 40)
        if code in OLD_SUFFIX:
            p = string(p + 12)
            p = string(p + 8)
            p += OLD_SUFFIX[code]
            compare = None
        elif code == 19000:
            p = string(p + 8)
            p = string(p + 8)
            p = string(p + 8)
            rgb = p + 24
            p += 216
            for _ in range(5):
                p = string(p)
            p = string(p + 4)
            p = string(p)
            p = string(p + 28)
            p = string(p)
            p = string(p + 8)
            p = string(p)
            p = string(p)
            p += 4
            ref = u32(b, a + 8)
            expected = tuple(((ref >> i) & 255) / 255 for i in (0, 8, 16))
            alternate = tuple(((result[0] >> i) & 255) / 255 for i in (0, 8, 16))
            value = struct.unpack_from('<3f', b, rgb)
            dist = lambda x: max(abs(a - b) for a, b in zip(x, value))
            compare = [rgb, dist(expected), dist(alternate), dist(expected[::-1]),
                       *[dist(struct.unpack_from('<3f', b, rgb + j))
                         for j in SHIFTS]]
        else:
            raise ValueError('nonempty color rows at an untested save code')
        if p > limit:
            raise ValueError('row exceeds archive')
        rows.append([a, p, h, marks, compare])
        a = p
    if a + 14 > limit or u16(b, a) or u32(b, a + 6):
        raise ValueError('color footer')
    return a + 14, rows


def list_ref(b, p):
    if b.startswith(LIST, p):
        q = p + len(LIST)
        kind = 'literal'
    elif 0x8000 <= u16(b, p) < 0xffff:
        q = p + 2
        kind = 'short'
    else:
        return None
    n = u16(b, q)
    return q, q+2, n, kind


def annotation(b, p, code, boundary):
    info = list_ref(b, p)
    if info is None:
        return None
    q, a, n, kind = info
    if not n:
        if a + 42 <= len(b) and (u32(b, a), u32(b, a+4)) == (200, 199):
            for z in (a+38, a+42+4*u32(b, a+8)):
                if z > len(b) or not b.startswith(MARK, z):
                    continue
                if z != a+38 and not all(199 <= u32(b, j) <= 200 for j in range(a+12, z-30, 4)):
                    continue
                return [p, q, a, 0, kind, z, 'emptyBeforeLiteralMark']
        return None
    if a != boundary or not 1 <= n <= 250 or not b.startswith(A, a):
        return None
    tail = 30 if code < 10000 else 32 if code < 12000 else 48
    try:
        g, z = group(b, a, code, n, tail)
    except (ValueError, struct.error, AssertionError, IndexError):
        return None
    try:
        form, _, _ = trailer(b, z, code, max(x[-1] for x in g), n)
    except (ValueError, struct.error, AssertionError, IndexError):
        form = None
    return [p, q, a, n, kind, z, form]


def manager_candidates(b, p, code):
    z = p + MANAGER_WIDTH[code]
    yield z, 'base'
    if code < 10000:
        return
    # The checked extended form inserts six words before the annotation list.
    words = struct.unpack_from('<4I', b, z-8)
    if (words[0] == words[2] == 1 and words[1] == u32(b, z-14)
            and words[3] in (30, 31) and b[z+8:z+24] == bytes(16)):
        yield z+24, 'sixWordExtension'


def main(root, maps, output):
    seen = set()
    counts = defaultdict(Counter)
    failures = []
    out = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        if d in seen:
            continue
        seen.add(d)
        for s in f['streams']:
            if s['type'] != 'Config-N' or code not in MANAGER_WIDTH:
                continue
            b, i = s['data'], s['id']
            v = b.find(V)
            if v < 0:
                continue
            T = counts[code]
            T['standardViewClass'] += 1
            try:
                views = list(standard_views(b, v, code))
            except (ValueError, struct.error, AssertionError, IndexError):
                failures.append([d, i, code, v, 'view group'])
                continue
            end = views[-1][4]
            if not b.startswith(BRIDGE + COLOR, end):
                failures.append([d, i, code, end, 'view and color boundary'])
                continue
            k, q = end+9, end+9+len(COLOR)
            predicted, rows = -1, None
            witnessed = b.find(SKETCH, q)
            try:
                predicted, rows = read_color(b, q, code, len(b))
            except (ValueError, struct.error, AssertionError, IndexError):
                pass
            if predicted != witnessed or witnessed < 0 or not b.startswith(SKETCH, predicted):
                failures.append([d, i, code, end, 'color row boundary', predicted, witnessed])
                continue
            n = u32(b, q)
            assert n == len(rows)
            T['colorBoundaries'] += 1
            T['colorRows'] += n
            T['nonemptyColorTables'] += n != 0
            T['colorTableBytes'] += predicted - k
            T['shiftedViewBoundaries'] += sum(
                b.startswith(BRIDGE+COLOR, end+shift) for shift in SHIFTS)
            controls = [(q+j, None) for j in SHIFTS] + [(q, n+1), (q, n-1)]
            for p0, nn in controls:
                try:
                    predicted_wrong, unused = read_color(b, p0, code, len(b), nn)
                    label = 'wrongCountMatches' if nn is not None else 'shiftedColorMatches'
                    T[label] += predicted_wrong == witnessed
                except (ValueError, struct.error, AssertionError, IndexError):
                    pass
            m = predicted + len(SKETCH)
            a = b.find(A, m)
            found = []
            if a >= 0:
                for z, kind in manager_candidates(b, m, code):
                    form = annotation(b, z, code, a)
                    if form is not None:
                        found.append([kind, form])
                        T['validatedManagers'] += 1
                        T['managerBase'] += kind == 'base'
                        T['emptyAnnotationBeforeMark'] += form[3] == 0
                        T['literalLists'] += form[4] == 'literal'
                        T['managerAnnotationRecords'] += form[3]
                        T['knownAnnotationTrailer'] += bool(form[-1])
                    for shift in SHIFTS:
                        try:
                            T['shiftedAnnotationListMatches'] += annotation(b, z+shift, code, a) is not None
                        except (ValueError, struct.error, IndexError):
                            pass
            assert len(found) <= 1
            if not found:
                T['managerVariants'] += 1
            out.append([d, i, code, v, end, k, q, predicted, m, a, n, rows,
                        found[0] if found else None])
    analyzed = sum(counts.values(), Counter())
    for label in ('shiftedViewBoundaries', 'shiftedColorMatches', 'wrongCountMatches',
                  'shiftedAnnotationListMatches'):
        analyzed.setdefault(label, 0)
    results = dict(totals=analyzed, bySaveCode=counts,
                   parts=len({r[0] for r in out}), rows=sorted(out), failures=sorted(failures))
    output.write_text(json.dumps(results, sort_keys=True, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
