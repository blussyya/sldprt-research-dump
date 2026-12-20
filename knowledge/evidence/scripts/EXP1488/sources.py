"""Freeze scope-qualified exact-root and whole-interval EDGE keys."""
import argparse
import json
import lzma
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument('root', type=Path, help='public knowledge/evidence/scripts directory (or scratch root with --local-proof-layout)')
parser.add_argument('--local-proof-layout', action='store_true')
args = parser.parse_args()
root = args.root
mapping = {
 'native-conic-trims/proof-60.ndjson':'EXP1463/proof-60.ndjson.xz',
 'native-cylinder-trims/limit-priority-60.ndjson':'EXP1467/limit-priority-60.ndjson.xz',
 'native-cylinder-trims/closed-two-turn-60.ndjson':'EXP1472/closed-two-turn-60.ndjson.xz',
 'native-cylinder-trims/finite-two-turn-60.ndjson':'EXP1474/finite-two-turn-60.ndjson.xz',
 'native-cone-cylinder/proof-60.ndjson':'EXP1476/proof-60.ndjson.xz',
 'native-cone-cylinder/parallel-60.ndjson':'EXP1476/parallel-60.ndjson.xz',
 'native-torus-precision/parallel-arcs-70.ndjson':'EXP1456/parallel-arcs-70.ndjson.xz',
 'native-torus-precision/perpendicular-60.ndjson':'EXP1461/perpendicular-60.ndjson.xz',
 'native-swept-raw/proof.ndjson':'EXP1485/proof.ndjson.xz',
 'native-plane-exact-check/proof.ndjson':'EXP1483/proof.ndjson.xz',
 'native-plane-torus/oriented-final.ndjson':'EXP1473/oriented-final.ndjson.xz',
 'native-plane-torus/interval/proof.json':'EXP1484/proof.json.xz',
}
def data(p):
    f = root / (p if args.local_proof_layout else mapping[p])
    return lzma.open(f, 'rt').read() if f.suffix == '.xz' else f.read_text()
CLOSED_CONE_CYLINDER = {
    ('95c5930b03269ec11a0939b4ef087d2755a28318ae9d08e7c6b6993746e0d046', 221),
    ('95c5930b03269ec11a0939b4ef087d2755a28318ae9d08e7c6b6993746e0d046', 300),
    ('998e09d51afb31bbc6fbcab2c70902ba2766753be72b2f590197b130b888fdf1', 5376),
    ('998e09d51afb31bbc6fbcab2c70902ba2766753be72b2f590197b130b888fdf1', 5475),
    ('c31a926d4541310894c0d1b78b2ee03dee9fa77b5e731b1b2f6f8a5743da08dc', 657),
    ('cce90d9f9068c84adad2a0506d4ddf2f8041b76f800144904b56a5cf87543674', 269),
    ('cce90d9f9068c84adad2a0506d4ddf2f8041b76f800144904b56a5cf87543674', 414),
    ('d1b687388720db5db7f1fa7aa15e33797757845d121c34705c7f540184011b60', 142),
    ('d34c6b430dd4dfdac90381c68bd4fe82b03c177f0065648ec6bfbfb27a2d3912', 7396),
    ('d34c6b430dd4dfdac90381c68bd4fe82b03c177f0065648ec6bfbfb27a2d3912', 7471),
}
rows = []


def nd(p):
    return [json.loads(s) for s in data(p).splitlines()]


def add(r, family, proof, cls):
    rows.append([r['h'], r['edge'], family, proof, r.get('curve'), cls])


for r in nd('native-conic-trims/proof-60.ndjson'):
    if r['status'] == 'certified':
        cls = 'finite_1nm' if r['vertexUpperZeptometres'] <= 10**12 else 'finite_vertex_over_1nm'
        add(r, 'cone/plane', 'EXP1463', cls)

for r in nd('native-cylinder-trims/limit-priority-60.ndjson'):
    if r['status'] == 'certified':
        cls = 'finite_1nm' if r['seed'] == 'native vertices' else 'closed_full_edge'
        add(r, 'cylinder/cylinder', 'EXP1467', cls)

for r in nd('native-cylinder-trims/closed-two-turn-60.ndjson'):
    if r['status'] == 'closed two-turn component':
        add(r, 'cylinder/cylinder', 'EXP1472', 'closed_full_edge')

for r in nd('native-cylinder-trims/finite-two-turn-60.ndjson'):
    if r['status'] == 'finite two-turn component':
        cls = 'finite_1nm' if r['chartFiniteOrdered'] else 'finite_chart_order_refusal'
        add(r, 'cylinder/cylinder', 'EXP1474', cls)

for file in ('proof-60.ndjson', 'parallel-60.ndjson'):
    for r in nd('native-cone-cylinder/' + file):
        if r['status'] == 'analytic section':
            # These 10 complete rings lack actual EDGE vertices. Their H/H
            # codes cannot be the gate: one other H/H row has actual vertices.
            closed = (r['h'], r['edge']) in CLOSED_CONE_CYLINDER
            add(r, 'cone/cylinder', 'EXP1476', 'closed_full_edge' if closed else 'finite_1nm')

for r in nd('native-torus-precision/parallel-arcs-70.ndjson'):
    if r['status'] == 'certified':
        assert r['vertexToAnalyticEndpointMetresUpper'] < 1e-9
        add(r, 'cylinder/torus', 'EXP1456', 'finite_1nm')

for r in nd('native-torus-precision/perpendicular-60.ndjson'):
    if r['status'] == 'certified':
        assert r['vertexGapMetresUpper'] < 1e-9
        add(r, 'cylinder/torus', 'EXP1461', 'finite_1nm')
    if r['status'] == 'certified prefix':
        add(r, 'cylinder/torus', 'EXP1461', 'partial_prefix')

for r in nd('native-swept-raw/proof.ndjson'):
    if (r['status'] == 'strict hull on selected root' and r['strictMarginSquareMetres'] > 0
        and len(r['vertexError']) == 2 and all(v[1] <= 1e-9 for v in r['vertexError'])
        and r['chartWrongRoot'] == r['chartNoRoot'] == 0
        and (r['maxChartErrorMetres'] is None or r['maxChartErrorMetres'] <= 1e-9)):
        add(r, 'cylinder/swept', 'EXP1485', 'finite_1nm')

for r in nd('native-plane-exact-check/proof.ndjson'):
    if r['exact'] == 'strict signed numerator':
        assert min(r['orientation']) > 0 and r['sampleCount'] == 65 and r['heldErr'] <= 1e-9 and r['otherRoot'] == 0
        cls = 'finite_1nm' if r['boundErr'] <= 1e-9 else 'finite_vertex_over_1nm'
        add(r, 'bspline/plane', 'EXP1483', cls)

plane = {(r['h'], r['edge']):r for r in nd('native-plane-torus/oriented-final.ndjson') if r.get('alignedSense') is True}
for r in json.loads(data('native-plane-torus/interval/proof.json')):
    if r['status'] == 'certified cut' and r['shortArc'] and r['orientation'] and r['lower'] > 0:
        q = plane[r['h'], r['edge']]
        add(q, 'plane/torus', 'EXP1484', 'finite_1nm')

print(json.dumps(sorted(rows),separators=(',',':')))
