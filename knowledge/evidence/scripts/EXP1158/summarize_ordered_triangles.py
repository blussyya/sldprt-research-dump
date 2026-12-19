"""Measure ordered float32 triangle parity in the reconstructed fillet scope."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def count(path):
    data = json.loads(lzma.decompress(path.read_bytes()))
    all_faces, simple = Counter(), Counter()
    modes = Counter()
    results = {'allMatchedDisplay': defaultdict(Counter), 'regularTwoRows': defaultdict(Counter)}
    collisions = defaultdict(Counter)
    for q in data:
        for r in q['rows']:
            all_faces['predictedFaces'] += 1
            if len(r['checks']) != 1:
                continue
            w, = r['checks']
            all_faces['matchedDisplayFaces'] += 1
            all_faces['triangles'] += w['triangles']
            regular = w['gridError'] <= 4e-5 and w['endRows'] == w['vertices']
            if regular:
                simple['faces'] += 1
                simple['triangles'] += w['triangles']
                modes[w['ordered']['mode']] += 1
                key = (round(w['angle'], 5), round(r['radius'], 8))
                collisions[key][w['size']] += 1
            for mode, v in w['ordered'].items():
                if mode == 'mode' or v is None:
                    continue
                a = results['allMatchedDisplay'][mode]
                a['orderedTriangles'] += v['triangles']
                a['fullFaces'] += v['full']
                if regular:
                    b = results['regularTwoRows'][mode]
                    b['orderedTriangles'] += v['triangles']
                    b['fullFaces'] += v['full']
    return dict(allFaces=all_faces, regularTwoRows=simple, modes=modes, results=results,
                angleRadiusCollisions=[dict(angleRadians=a, radiusMetres=r, sectors=c)
                                       for (a, r), c in sorted(collisions.items()) if len(c)>1])


if __name__ == '__main__':
    print(json.dumps({Path(p).name: count(Path(p)) for p in sys.argv[1:]}, indent=1, sort_keys=True))
