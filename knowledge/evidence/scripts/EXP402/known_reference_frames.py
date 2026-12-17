"""EXP-402. Use the earlier frame offsets to check dimensions skipped by the marker."""
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP400'))
from reference_dimension_frames import apply, inputs, nearest, triple, u32


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def main(fixtures, maps, points, placements, frames, out):
    points = {(d, i): rows for d, i, code, a, z, rows in load(points) if len(rows) == 52}
    placements = {(d, i, a + 15): (p, ans) for d, i, a, p, ans, ctrl in load(placements)}
    wanted = defaultdict(list)
    for d, i, fav, p, end in load(frames):
        assert end - p == 72
        wanted[d, i].append((fav, p))
    counts = Counter()
    rows = []
    for f in inputs(fixtures, maps):
        d = f['sha']
        for s in f['streams']:
            i, data = s['id'], s['data']
            targets = [(r[2], triple(data, r[0] + 84)) for r in points.get((d, i), [])
                       if r[2] != 0xffffffff]
            for fav, p in wanted.pop((d, i), []):
                a = p - 15
                assert u32(data, a - 12) == 2
                basis = [triple(data, p + k) for k in (0, 24, 48)]
                shift = triple(data, p + 72)
                ans = []
                for j, x in enumerate((493, 541)):
                    w, u, v = triple(data, a + x)
                    matches = nearest(targets, apply(basis, (u, v, w), shift))
                    ans.append(matches)
                    counts['pair' + str(j)] += bool(matches)
                    counts['unique' + str(j)] += len(matches) == 1
                prior = placements.pop((d, i, p), None)
                if prior is not None:
                    assert prior[1] == ans
                    counts['priorAgrees'] += 1
                else:
                    counts['additionalFrames'] += 1
                    counts['newFirstUnique'] += len(ans[0]) == 1
                    counts['newSecondUnique'] += len(ans[1]) == 1
                counts['frames'] += 1
                marker = data[a + 1337:a + 1345] == b'\xff' * 8
                counts['markerPresent'] += marker
                rows.append([d, i, a, fav, marker, ans])
    assert not wanted and not placements
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=counts, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
