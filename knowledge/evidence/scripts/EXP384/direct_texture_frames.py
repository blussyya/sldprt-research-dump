"""EXP-384. Check the texture frame in direct display streams."""
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP382'))
from texture_frame_check import geometry
from expanded_display_arrays import arr, inputs, shape


def main(fixtures, maps, out):
    counts = Counter()
    by_code = defaultdict(Counter)
    rows = []
    max_cosine = 0.0
    for f in inputs(fixtures, maps):
        code = f['version']
        c = by_code[code]
        for s in f['streams']:
            if s['type'] != 'DisplayLists':
                continue
            b = s['data']
            faces = [(a, z) for a, z, k, *_ in s['spans'] if k == 'displayGeometry']
            for (a, z), (stop, _) in zip(faces, faces[1:] + [(len(b), len(b))]):
                x, _ = arr(b, a, z, 4, 8)
                _, vertices = arr(b, x, z, 12, 100)
                candidates = [shape(b, z + offset, stop, vertices) for offset in (132, 140)]
                valid = [v for v in candidates if v is not None]
                if len(valid) != 1:
                    c['missingOrAmbiguousArrayShape'] += 1
                    continue
                fields, = valid
                p, u, q, r, _, n, m, k, _ = fields
                c['arrayShapes'] += 1
                if n or m or k:
                    c['nonempty'] += 1
                if not n == m == k == vertices:
                    continue
                stats = Counter()
                try:
                    err = geometry(b, a, z, fields, stats)
                except (AssertionError, TypeError):
                    c['notFrame'] += 1
                    continue
                max_cosine = max(max_cosine, err)
                c['facesWithFrames'] += 1
                c.update(stats)
                rows.append([f['sha'], s['id'], code, a, z, vertices,
                             [[p + 16, u], [u + 20, q], [q + 16, r]], stats])
    raw = json.dumps(sorted(rows), separators=(',', ':'), sort_keys=True).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    for c in by_code.values():
        counts.update(c)
    print(json.dumps(dict(totals=counts, byCode=by_code, maxAbsoluteCosine=max_cosine,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
