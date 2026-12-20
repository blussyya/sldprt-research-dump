"""Check the measured scope and retained refusals."""
import json
from pathlib import Path
import sys

rows = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert len(rows) == len({(r['h'], r['edge']) for r in rows}) == 160
assert sorted({r['code'] for r in rows}) == [10000, 13000]
passed = [r for r in rows if r['limitErr'] <= 1e-9 and r['vertexErr'] <= 1e-9
          and r['positiveWeights'] and r['hullMarginMetres'] > 0]
assert len(passed) == 158
assert sum(r['count'] for r in rows) == 310
assert all(r['inside'] == r['count'] and r['held'] <= 3.03e-14
           and r['sample'] == 65 and r['minDisc'] > 0 for r in rows)
assert all(r['directOrder'] == r['sameSense'] and
           all(v*r['sg'] > 0 for v in r['endSigns']) for r in rows)
assert all(r['opp'] is None or r['opp'] >= 0.000675 for r in rows)
refused = [r for r in rows if r not in passed]
assert {r['edge'] for r in refused} == {9481, 9567}
near = next(r for r in refused if r['edge'] == 9567)
assert near['limitChecks'][0]['rootMetres'] > 4e-6
assert near['limitChecks'][0]['otherRootMetres'] > 4e-6
assert near['limitChecks'][1]['rootMetres'] < 1e-15
vertex = next(r for r in refused if r['edge'] == 9481)
assert vertex['limitErr'] < 1e-9 < vertex['vertexErr']
print('158/160 certified at 1 nm; all 310 chart interiors checked.')
