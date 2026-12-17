"""EXP-184. Test the remaining sketch handles against records after the arcs."""
import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP183'))
from arrays import arrays, candidates, inputs, u16, u32

# The eight bytes at +5 need not all be ff.
PATTERN = re.compile(rb'\xff\xff\x1f\x00[\x01\x03].{8}\x00\x00\x80\xbf.{14}\x00\x00\x80\xbf', re.S)
stats = Counter()
raw = []


def lookup(b, group):
    refs = defaultdict(set)
    for slot, (_, _, _, p, _, _) in enumerate(group):
        refs[u16(b, p)].add(slot)
        refs[u16(b, p+2)].add(slot)
    return refs


def extra(b, z, code):
    short = PATTERN.match(b, z+12)
    if short:
        count = u16(b, z-2)
        marks = list(range(z+12, z+12+104*count, 104))
        assert all(PATTERN.match(b, i) for i in marks)
    else:
        count = u16(b, z+6)
        marks = [m.start() for m in PATTERN.finditer(b, z+20)][:count]
        assert len(marks) == count and marks[0] == z+20
    stats['at12' if short else 'at20'] += len(marks)
    result = []
    for p, stop in zip(marks, marks[1:]+[min(marks[-1]+2000, len(b)-140)]):
        stats['otherMark'] += b[p+5:p+13] != b'\xff'*8
        rows = [r for r in candidates(b, p, stop, code) if r[0] == 's']
        assert len(rows) == 1
        result.append(rows[0])
    return result


def check(d, i, code, b, row):
    a, z, points, lines, arcs, _ = row
    more = extra(b, z, code)
    got = lookup(b, more)
    known = lookup(b, lines)
    for idx, slots in lookup(b, arcs).items():
        known[idx].update(slots)
    stats['sgSplineHandle'] += b'sgSplineHandle' in b[a:z]
    stats['sgEllipseHandle'] += b'sgEllipseHandle' in b[a:z]
    tested = []
    for idx, point in enumerate(points):
        for h in point[-1]:
            if h in known[idx]:
                continue
            assert h in got[idx]
            tested.append([idx, h])
            stats['shiftedHits'] += h+1 in got[idx]
            stats['sameID'] += h == u32(b, more[h][1]+4)
    stats['arrays'] += 1
    stats['handles'] += len(tested)
    stats['arraysWithMisses'] += bool(tested)
    stats['badReferences'] += sum(max(u16(b, x), u16(b, x+2)) >= len(points)
                                  for _, _, _, x, _, _ in more)
    raw.append([d, i, a, z, tested, [[s, t, p, e] for _, s, e, p, t, _ in more]])
    return [(s, e) for _, s, e, *_ in more]


def main(root, maps, out):
    gaps = gzip.decompress((BASE/'EXP183/remaining.json.gz').read_bytes())
    ref = json.loads((BASE/'EXP183/counts.json').read_text())
    assert hashlib.sha256(gaps).hexdigest() == ref['remainingSHA256']
    open_ranges = {(d, i): ranges for d, i, ranges in json.loads(gaps)}
    for f in inputs(root, maps):
        d = f['sha'][:8]
        for stream in f['streams']:
            if stream['type'] != 'Config-N-ResolvedFeatures':
                continue
            b, i, code = stream['data'], stream['id'], f['version']
            last = 0
            for row in arrays(b, code):
                z = row[1]
                if b[z:z+30] == bytes(30):
                    continue
                for a, end in check(d, i, code, b, row):
                    assert a >= last and any(s <= a < end <= e for s, e in open_ranges[d, i])
                    last = end
                    stats['prefixBytes'] += end-a
    assert stats['handles'] == ref['stats']['moreMisses']
    payload = json.dumps(raw, separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(payload, mtime=0))
    print(json.dumps(dict(stats=stats, rangesSHA256=hashlib.sha256(payload).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
