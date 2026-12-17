"""EXP-395. Read counted sketch-pattern relation records and check both links."""
import bisect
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
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 193)]
from arrays import arrays, inputs, u16, u32
from relations import endpoints

PREFIX = bytes.fromhex('39 00 00 00 02 00 00 00 00 00 fe ff 00 00')
SIZE = 126
EPS = 1e-9


def record(data, start):
    if start < 2 or start + SIZE > len(data):
        return None
    if u32(data, start + 8) != 0xffffffff or not data.startswith(PREFIX, start + 28):
        return None
    if data[start + 74:start + 82] != b'\xff' * 8:
        return None
    handles = []
    for off in (42, 54):
        p = start + off
        tag, index = struct.unpack_from('<HH', data, p)
        if not 0x8000 <= tag < 0xffff or data[p + 4:p + 12] != b'\xff' * 4 + bytes(4):
            return None
        handles.append([tag, index])
    tail = struct.unpack_from('<10H', data, start + 106)
    return handles, tail


def cycles(links):
    left = set(range(len(links)))
    lengths = []
    while left:
        start = i = min(left)
        length = 0
        while i in left:
            left.remove(i)
            i = links[i][2]
            length += 1
        assert i == start
        lengths.append(length)
    return lengths


def geometry(data, context, rr):
    c = Counter()
    if context is None:
        return c, []
    _, _, pts, lines, _, _ = context
    xy = [struct.unpack_from('<dd', data, r[3] + 2) for r in pts]
    by_section = defaultdict(list)
    for j, (handles, tail) in enumerate(rr):
        (_, a), (_, b) = handles
        seed = endpoints(data, lines, xy, a)
        target = endpoints(data, lines, xy, b)
        if seed is None or target is None:
            c['noUsableLinePair'] += 1
            continue
        c['linePairs'] += 1
        v = [(w[0] - q[0], w[1] - q[1]) for q, w in zip(seed, target)]
        c['translated'] += math.dist(*v) <= EPS
        c['reversedTargetsTranslated'] += math.dist(*[(w[0] - q[0], w[1] - q[1])
                                                       for q, w in zip(seed, target[::-1])]) <= EPS
        for shift in (-1, 1):
            next_target = endpoints(data, lines, xy, b + shift) if b + shift >= 0 else None
            if next_target is not None:
                c['shiftedPairs' + str(shift)] += 1
                c['shiftedTranslated' + str(shift)] += math.dist(*[
                    (w[0] - q[0], w[1] - q[1]) for q, w in zip(seed, next_target)
                ]) <= EPS
        if math.dist(*v) <= EPS and tail[4]:
            by_section[tail[0], tail[5], tail[7]].append((j, tail[4], v[0]))
    models = []
    for key, group in sorted(by_section.items()):
        # A group needs more than one instance index and a record at index one.
        first = next((v for _, k, v in group if k == 1), None)
        n = len({k for _, k, _ in group})
        if first is None or n < 2:
            continue
        good = [math.dist((first[0] * k, first[1] * k), v) <= EPS for _, k, v in group]
        c['testedSteps'] += len(group)
        c['matchingSteps'] += sum(good)
        models.append([key, n, len(group), sum(good)])
    return c, models


def main(fixtures, maps, out):
    by_code = defaultdict(Counter)
    rows = []
    for fixture in inputs(fixtures, maps):
        sha, code = fixture['sha'], fixture['version']
        for stream in fixture['streams']:
            if stream['type'] != 'Config-N-ResolvedFeatures':
                continue
            data, stream_id = stream['data'], stream['id']
            hits = list(re.finditer(re.escape(PREFIX), data))
            if not hits:
                continue
            c = by_code[code]
            c['markers'] += len(hits)
            records = {}
            for hit in hits:
                p = hit.start() - 28
                parsed = record(data, p)
                if parsed is not None:
                    records[p] = parsed
            c['recordShapes'] += len(records)
            sketch = list(arrays(data, code)) if records else []
            ends = [r[1] for r in sketch]
            for a in sorted(records):
                if a - SIZE in records:
                    continue
                p, rr = a, []
                while p in records:
                    rr.append(records[p])
                    p += SIZE
                n = len(rr)
                if n != u16(data, a - 2):
                    c['countMismatchRuns'] += 1
                    c['countMismatchRows'] += n
                    continue
                links = [row[1] for row in rr]
                if not all(own == k and max(prev, succ) < n and
                           links[prev][2] == k and links[succ][1] == k
                           for k, (_, prev, succ, own, *_) in enumerate(links)):
                    c['rejectedLinks'] += 1
                    continue
                c['lists'] += 1
                c['linkedRows'] += n
                cycle_sizes = cycles(links)
                c['multipleCycles'] += len(cycle_sizes) > 1
                c['oneWordLaterCountMatches'] += u16(data, a) == n
                k = bisect.bisect_right(ends, a) - 1
                context = sketch[k] if k >= 0 else None
                geom, steps = geometry(data, context, rr)
                if geom['translated'] == n:
                    c['allLinesTranslatedLists'] += 1
                if geom['linePairs'] != n:
                    c['listsWithoutCompleteLineCheck'] += 1
                c.update(geom)
                rows.append([sha, stream_id, code, a - 2, p, cycle_sizes,
                             None if context is None else context[0], geom, steps, rr])
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    totals = Counter()
    for c in by_code.values():
        totals.update(c)
    print(json.dumps(dict(totals=totals, byCode=by_code, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
