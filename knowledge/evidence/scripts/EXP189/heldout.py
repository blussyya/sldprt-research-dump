"""EXP-189. Check sketch slots and spline parameters on two unseen collections."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183, 184, 185, 187, 188)]
from arrays import arrays, inputs, u16, u32
from flags import gather
from later import extra
from references import archive
from splines import MODES, evaluate, payload

TOL = 1e-9  # metres


def check(b, code, row, c, raw, d, i):
    a, z, pts, lines, arcs, _ = row
    c['arrays'] += 1
    xy = [(*struct.unpack_from('<dd', b, p+2), 0) for _, _, _, p, _, _ in pts]
    slots, centres, use, added = defaultdict(set), Counter(), Counter(), Counter()
    for name, h, word, l, r, centre, end in gather(b, z, code, lines, arcs):
        if word & 1:
            continue
        assert max(l, r, centre or 0) < len(pts)
        for v in (l, r):
            use[v] += 1
            slots[v].add(h)
        if centre is not None:
            centres[centre] += 1
            use[centre] += 1
        if name == 'ellipse':
            added.update(struct.unpack_from('<4H', b, end+2))
    more = extra(b, z, code) if b[z:z+30] != bytes(30) else []
    for kind, start, _, _, end, _ in pts+lines+arcs+more:
        ptr = start+(45 if kind == 'p' else 43)
        if u16(b, ptr):
            archive(b, ptr, end)
            c['externalReferences'] += 1
    if more and more[0][1] == z+12:
        c['splineLists'] += 1
        for h, (_, begin, end, point, flags, _) in enumerate(more):
            limit = more[h+1][1] if h+1 < len(more) else len(b)
            c['splineRecords'] += 1
            x = payload(b, end, limit, pts, check_repeated_knots=False)
            if x is None:
                c['nullSplineRecords'] += 1
                continue
            _, _, hs, name, curve = x
            assert (hs[0], hs[-1]) == struct.unpack_from('<HH', b, point)
            if not (u32(b, flags) & 1):
                added.update(hs[1:-1])
            c['splineHandles'] += len(hs)
            if curve is None:
                c['noKnotSplineRecords'] += 1
                continue
            q, ctrl, stop, off, tail, degree, k, cp, mode, values = curve
            vk = set(k[degree:-degree])
            errors = [min(math.dist(xy[j], evaluate(k, cp, degree, v)) for v in vk) for j in hs]
            c['splineKnotMisses'] += sum(e > TOL for e in errors)
            if mode not in MODES:
                assert values[0] == k[degree] and values[-1] == k[-degree-1]
                active = [v for v in values if k[degree] < v < k[-degree-1]]
                pars = [values[0], *active, values[-1]]
                assert len(pars) == len(hs)
                pe = [math.dist(xy[j], evaluate(k, cp, degree, p)) for j, p in zip(hs, pars)]
                c['parameterChecks'] += len(pe)
                c['parameterMisses'] += sum(e > TOL for e in pe)
                c['repeatKnotRuleFailures'] += values != k[2:-2]
                c['parameterReversalMisses'] += sum(math.dist(xy[j], evaluate(k, cp, degree, p)) > TOL
                                                    for j, p in zip(hs, reversed(pars)))
                raw.append([d, i, a, h, q, off+20, tail, max(pe), max(errors)])
    for j, (_, _, e, p, _, hs) in enumerate(pts):
        c['points'] += 1
        c['inlineHandles'] += len(hs)
        c['missingInlineHandles'] += sum(h not in slots[j] for h in hs)
        c['centreMisses'] += centres[j] != u16(b, e-42)
        stored = u16(b, p+20)
        c['pointUseMissesBefore'] += use[j] != stored
        c['pointUseMissesAfter'] += use[j]+added[j] != stored


def baseline_parameters(root, maps):
    c = Counter()
    for f in inputs(root, maps):
        code = f['version']
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            for a, z, pts, lines, arcs, _ in arrays(b, code):
                if b[z:z+30] == bytes(30):
                    continue
                more = extra(b, z, code)
                if more[0][1] != z+12:
                    continue
                for h, (_, _, end, _, _, _) in enumerate(more):
                    limit = more[h+1][1] if h+1 < len(more) else len(b)
                    x = payload(b, end, limit, pts)
                    if x is None or x[-1] is None:
                        continue
                    _, _, hs, _, (_, _, _, _, _, degree, k, cp, mode, values) = x
                    if mode in MODES:
                        continue
                    pars = [values[0], *(v for v in values if values[0] < v < values[-1]), values[-1]]
                    assert len(pars) == len(hs)
                    for j, t in zip(hs, pars):
                        q = (*struct.unpack_from('<dd', b, pts[j][3]+2), 0)
                        c['checks'] += 1
                        c['misses'] += math.dist(q, evaluate(k, cp, degree, t)) > TOL
    return c


def main(root, maps, baseline_root, baseline, dest):
    old = {p.name.split('.')[0] for p in baseline.glob('*.json.gz')}
    by_code, by_set, raw = defaultdict(Counter), defaultdict(Counter), []
    seen = set()
    sources = defaultdict(list)
    for p in sorted((root/'test files online').rglob('*')):
        if p.suffix.lower() == '.sldprt':
            path = p.relative_to(root/'test files online').as_posix()
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            assert digest not in old
            sources[digest].append(path)
    for f in inputs(root, maps):
        digest, code = f['sha'], f['version']
        if digest in seen:
            continue
        seen.add(digest)
        subset = 'CherryMX' if sources[digest][0].startswith('keys/') else 'NIST'
        c = Counter(parts=1, streamBytes=sum(t['n'] for t in f['streams']), streams=len(f['streams']))
        for s in f['streams']:
            if s['type'] == 'Config-N-ResolvedFeatures':
                for row in arrays(s['data'], code):
                    check(s['data'], code, row, c, raw, digest[:8], s['id'])
        by_code[code].update(c)
        by_set[subset].update(c)
    r = dict(byCode=by_code, bySource=by_set, parameterRecords=raw, fixturePaths=sources)
    dest.write_bytes(gzip.compress(json.dumps(r, sort_keys=True, separators=(',', ':')).encode(),
                                   mtime=0))
    before = baseline_parameters(baseline_root, baseline)
    print(json.dumps(dict(byCode=by_code, bySource=by_set, baseline=before, records=raw),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
