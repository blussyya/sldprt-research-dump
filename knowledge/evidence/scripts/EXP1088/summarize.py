"""Summarize float32 comparisons for the regular cylinder strips."""
from collections import Counter
import json
from pathlib import Path
import sys

data = json.loads(Path(sys.argv[1]).read_text())
assert data['issues'] == {'unmatchedFaces': 0}
rows = [r for r in data['rows'] if sum(r['extras']) == 0 and len(r['strips']) == 1]
assert len(rows) == 5390 and all(r['rawFrame'] for r in rows)
report = {}
for group in ('all', 'original', 'net'):
    subset = [r for r in rows if group in ('all', r['group'])]
    vertices = sum(r['vertexCount'] for r in subset)
    position, strips, normal, near = (Counter() for _ in range(4))
    for row in subset:
        assert row['normalBits']['read'] == row['vertexCount']
        for name, count in row['bitPositions'].items():
            if name != 'diagnostic':
                position[name] += count
                strips[name] += count == row['vertexCount']
        normal.update(row['normalBits']['exact'])
        near.update(row['normalBits']['near'])
    report[group] = dict(faces=len(subset), files=len({r['file'] for r in subset}),
                         vertices=vertices, exactPositions=position, exactStrips=strips,
                         exactNormals=normal, nearNormals=near)
assert report['all']['vertices'] == 274854
print(json.dumps(report, sort_keys=True, indent=2))
