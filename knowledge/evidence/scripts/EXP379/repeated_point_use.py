"""EXP-379. Compare repeated sketch arrays without the point-use words."""
import gzip
import hashlib
import json

import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 184, 185)]
from arrays import arrays, inputs, u16
from flags import gather


def without(b, a, z, fields, delta=0):
    copy = bytearray(b[a:z])
    for p in fields:
        p += delta
        assert a <= p < z - 1
        copy[p - a:p - a + 2] = bytes(2)
    return hashlib.sha256(copy).digest()


def main(fixtures, maps, out):
    wanted = json.loads((BASE / 'EXP187/counts.json').read_text())['excessUses']
    unresolved = {(d, i, a): rows for d, i, a, rows in wanted}
    matched = set()
    counts = Counter()
    spans = []
    for f in inputs(fixtures, maps):
        d, code = f['sha'], f['version']
        same = defaultdict(list)
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b, i = s['data'], s['id']
            for a, z, pts, lines, arcs, _ in arrays(b, code):
                fields = [p + 20 for _, _, _, p, _, _ in pts]
                use = tuple(u16(b, p) for p in fields)
                counts['arrays'] += 1
                key = (d[:8], i, a)
                if key in unresolved:
                    matched.add(key)
                    counts['unresolvedPoints'] += len(unresolved[key])
                    counts['sixZeroBytesAtRelationCounts'] += b[z + 38:z + 44] == bytes(6)
                same[without(b, a, z, fields)].append([i, a, z, use, b, fields])
        for group in same.values():
            if len(group) < 2:
                continue
            counts['duplicateGeometryGroups'] += 1
            counts['arraysInDuplicateGroups'] += len(group)
            variants = {v[3] for v in group}
            if len(variants) < 2:
                continue
            counts['groupsWithChangedUse'] += 1
            counts['arraysWithChangedUse'] += len(group)
            counts['pointSlotsWithChangedUse'] += sum(len(set(seq)) > 1 for seq in zip(*variants))
            counts['sameIfZeroingWordBefore'] += len({without(b, a, z, fields, -2)
                                                     for _, a, z, _, b, fields in group}) == 1
            counts['sameIfZeroingWordAfter'] += len({without(b, a, z, fields, 2)
                                                    for _, a, z, _, b, fields in group}) == 1
            cases = []
            for i, a, z, use, b, fields in group:
                counts['changedArraysInPriorUnresolved'] += (d[:8], i, a) in unresolved
                r = next(r for r in arrays(b, code) if r[0] == a)
                _, end, pts, lines, arcs, _ = r
                visits = Counter()
                for _, _, flags, left, right, centre, _ in gather(b, end, code, lines, arcs):
                    if flags & 1:
                        continue
                    visits.update((left, right))
                    if centre is not None:
                        visits[centre] += 1
                cases.append([i, a, z, use, [visits[j] for j in range(len(pts))]])
            spans.append([d, code, cases])
    counts['unresolvedArraysInInputs'] = len(matched)
    raw = json.dumps(sorted(spans), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=counts, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
