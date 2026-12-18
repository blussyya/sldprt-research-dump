import json
import sys
from pathlib import Path

depths, result = (json.loads(p.read_text()) for p in map(Path, sys.argv[1:3]))
counts = result['counts']
assert len(depths) == counts['scopes'] == counts['storedDepthMagnitudeMatch'] == 27
assert counts['storedDepthSignedMatch'] == 2 and counts['shiftedDepthCandidateMatch'] == 0
assert {(d, i) for d, i, *_ in depths} == {(d, i) for d, i, *_ in result['rows']}
ranges = []
for d, i, *row in depths:
    _, _, _, (h, mark, a, end) = row[-1]
    assert h < mark < a < end
    ranges.append([d, i, a, a+8, 'extrusionDepth.magnitude'])
print(json.dumps({'fields': sorted(ranges)}, sort_keys=True, separators=(',', ':')))
