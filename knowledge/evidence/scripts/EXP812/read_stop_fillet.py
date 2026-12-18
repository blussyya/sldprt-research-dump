"""EXP-812. Match the first fillet's named sides to the 24 stop profiles."""
import json
import math
import lzma
import struct
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{i}') for i in (183, 192, 203, 213, 486, 790, 805, 811)]
from arrays import arrays
from feature_nodes import candidates, features_tag, inputs, xml
from regions import group, R
from read_raised_extrusion import read as raised
from read_fillet_selection import KEY
from verify_template_radii import read_parameter, tag
from virtual import recover

T = 1e-9


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def span(a, b, v):
    u = (b[0]-a[0], b[1]-a[1])
    d = math.hypot(*u)
    if d <= T:
        return False
    r = (v[0]-a[0], v[1]-a[1])
    along = (r[0]*u[0]+r[1]*u[1])/d
    side = (r[0]*u[1]-r[1]*u[0])/d
    return -T <= along <= d+T and abs(side) <= T


def edge_row(b, p, version):
    s = u16(b, p)
    if s < 0x8000 or b[p+2:p+11] != bytes.fromhex('2d8002000000000000'):
        return None
    if b[p+47:p+63] != b'\xff'*16 or b[p+63:p+83] != bytes(20):
        return None
    if u32(b, p+83) != version or b[p+87:p+90] != bytes.fromhex('004d83'):
        return None
    if b[p+90:p+106] != bytes.fromhex('01000000000000000400000000030000') or b[p+110:p+126] != KEY:
        return None
    off = (132, 160, 188, 216)
    if any(b[p+k:p+k+4] != bytes.fromhex('4b824e02') for k in off):
        return None
    if [u32(b, p+k+4) for k in off] != [57, 57, 57, 39]:
        return None
    if u32(b, p+200) != 1 or u32(b, p+228) != 1 or u32(b, p+244) != version:
        return None
    return [p, u32(b, p+11), u32(b, p+106), u32(b, p+144), u32(b, p+172), u32(b, p+204)]


def main(root, maps, earlier, dest):
    prior, geom = raised(root, maps, json.loads(earlier.read_text()))
    f = next(f for f in inputs(root, maps) if f['sha'] == prior['file'])
    s = next(s for s in f['streams'] if s['id'] == prior['stream'])
    b, c = s['data'], f['version']
    kw = next(v for v in f['streams'] if v['type'] in ('KeyWords', 'KeyWords__ZLB'))
    index = {(int(x.get('id')), x.get('Name')): x.get('Type') for x in xml(kw) if x.get('id') and x.get('Name')}
    nodes = [(p, k) for p, _, k, n in candidates(b, features_tag(b)) if (k, n) in index and
             index[k, n] == 'Fillet']
    a, z = [p for p, _ in nodes]
    assert a == b.index(tag('Fillet_c'))+len(tag('Fillet_c'))
    assert nodes == [(225379, 472), (364964, 477)]
    r0 = b.index(tag('edgeRadiusObject_c'), a, z)
    t = r0-34
    L = t-96*314-4
    k = u16(b, L)
    assert k == 0x8055 and u16(b, L+2) == 96
    assert b[t:t+16] == struct.pack('<8H', k, 0, k, 0, k, 0, k, 0)
    assert b[t+30:t+34] == struct.pack('<2H', k, 1)
    assert (L, t) == (244063, 274211)
    rows = []
    by_selector = defaultdict(list)
    for i in range(96):
        p = L+4+314*i
        e = edge_row(b, p, c)
        assert e is not None and e[1] == 122
        assert all(edge_row(b, p+v, c) is None for v in (-2, 2))
        rows.append(e)
        by_selector[e[-1]].append(e)
    assert len({q[2] for q in rows}) == len(rows)
    assert set(by_selector) == {0, *range(100000, 100023)}
    assert all(len(v) == 4 for v in by_selector.values())
    A = list(arrays(b, c))
    V, _ = recover(b, c, A)
    G = next(q for q in A+[v[0] for v in V] if q[0] == 47913)
    L0 = [(*struct.unpack_from('<II', b, q[1]), struct.unpack_from('<HH', b, q[3]),
           u32(b, q[4])) for q in G[3]]
    _, _, reuse, _ = group(b, b.index(R)-4, c)
    _, regs, _, _ = group(b, 113479, c, reuse)
    p = prior['facePlane'][0]
    O = struct.unpack_from('<3d', b, p)
    M = struct.unpack_from('<9d', b, p+49)

    def pt(r):
        x, y = struct.unpack_from('<2d', b, r[3]+2)
        return (O[0]+M[0]*x+M[1]*y, O[2]+M[6]*x+M[7]*y)

    P = [pt(r) for r in G[2]]
    claimed = set()
    selected = []
    alt = 0
    boundary = defaultdict(set)
    by_ord = {}
    for q in geom['polygons']:
        j, i, _, poly, _, _, _, ports, _ = q
        raw = [L0[r[-1]] for r in regs[i][3]]
        options = []
        for t0 in (0, 1):
            ids = []
            for u, v in zip(poly, poly[1:]+poly[:1]):
                if any((math.dist(u, a) <= T and math.dist(v, b) <= T) or
                       (math.dist(u, b) <= T and math.dist(v, a) <= T) for a, b in ports):
                    ids.append(None)
                    continue
                only, = [r[t0] for r in raw if not r[-1]&1 and
                         span(P[r[2][0]], P[r[2][1]], u) and span(P[r[2][0]], P[r[2][1]], v)]
                ids.append(only)
            candidates0 = []
            for k0, v in by_selector.items():
                raw_set = {n for r in v for n in r[3:5]}
                assert len(raw_set) == 4
                p_set = set(ids) - {None}
                missing = raw_set-p_set
                if p_set <= raw_set and len(missing) == ids.count(None) and missing <= {129, 131}:
                    closed = [next(iter(missing)) if x is None else x for x in ids]
                    pair = {tuple(sorted((closed[l-1], m))): l for l, m in enumerate(closed)}
                    if all(tuple(sorted(h[3:5])) in pair for h in v):
                        candidates0.append((k0, v, pair, missing))
            if t0 == 0:
                options = candidates0
            else:
                alt += len(candidates0)
        (k0, v, pair, m), = options
        assert k0 not in claimed
        claimed.add(k0)
        at = [None]*4
        for e in v:
            corner = pair[tuple(sorted(e[3:5]))]
            assert at[corner] is None
            at[corner] = e[0]
            selected.append([e[0], j, i, corner])
        if m:
            (t1,) = m
            q0, q1 = ports[0]
            k1, = [k for k in range(2) if abs(q0[k]-q1[k]) <= T]
            boundary[t1].add((k1, round(q0[k1], 12)))
        by_ord[j] = at
    assert len(claimed) == 24 and len(selected) == 96
    assert set(boundary) == {129, 131} and all(len(v) == 1 for v in boundary.values())
    assert len(set.union(*boundary.values())) == 2
    dim = b.index(tag('ThreeDRadiusDim_c'), r0, z)+len(tag('ThreeDRadiusDim_c'))
    p, r = read_parameter(b, dim+6, 'D1')
    assert p == 274997 and r == .001
    centre = p+32
    assert b[centre:centre+24] == b[centre+24:centre+48]
    C = struct.unpack_from('<3d', b, centre)
    fields = []

    def add(lo, hi, label):
        fields.append([f['sha'][:8], s['id'], lo, hi, 'stopFillet.'+label])

    add(L,L+2,'listShortTag')
    add(L+2,L+4,'inputCount')
    for p0, *_ in rows:
        for u, w, name in [(0,2,'edgeComponentShortTag'),(2,4,'componentShortTag'),(4,11,'leadUnknown'),
                           (11,15,'bodyAtom'),(15,47,'componentWordsUnknown'),(47,63,'sentinel'),
                           (63,83,'componentLeadUnknown'),(83,87,'saveCodeCopy'),(87,88,'tagLeadUnknown'),
                           (88,90,'inlineEdgeClassTag'),(90,106,'edgeHeaderUnknown'),(106,110,'edgeWordUnknown'),
                           (110,126,'edgeMarker'),(126,132,'frameLeadUnknown'),(132,134,'firstFaceShortTag'),
                           (134,136,'firstFaceDocumentWordUnknown'),(136,140,'firstStopFeatureId'),
                           (140,144,'firstFaceTokenUnknown'),(144,148,'firstSideKey'),(148,160,'secondFrameLeadUnknown'),
                           (160,162,'secondFaceShortTag'),(162,164,'secondFaceDocumentWordUnknown'),
                           (164,168,'secondStopFeatureId'),(168,172,'secondFaceTokenUnknown'),(172,176,'secondSideKey'),
                           (176,188,'thirdFrameLeadUnknown'),(188,190,'thirdFaceShortTag'),
                           (190,192,'thirdFaceDocumentWordUnknown'),(192,196,'thirdStopFeatureId'),
                           (196,204,'selectorLeadUnknown'),(204,208,'stopSelector'),(208,216,'plateFrameLeadUnknown'),
                           (216,218,'plateFaceShortTag'),(218,220,'plateFaceDocumentWordUnknown'),
                           (220,224,'plateFeatureId'),(224,244,'secondComponentLeadUnknown'),
                           (244,248,'secondSaveCodeCopy'),(248,314,'componentTrailerUnknown')]:
            add(p0+u,p0+w,name)
    add(centre,centre+24,'measurementCentreMetres')
    add(centre+24,centre+48,'measurementCentreCopyMetres')
    proof = dict(file=f['sha'],stream=s['id'],save=c,feature=472,body=122,predecessor=57,
                 selectionRange=[L,t],width=314,typedRadius=[p,r],radiusObject=r0,
                 measurementOffsets=[centre,centre+24],typedRows=rows,
                 matchedProfileCorners=sorted(selected),secondaryKeyControls=alt,
                 shiftedRowControls=0,boundaryKeys=sorted(boundary),fields=fields)
    geom.update(radius=r,measure=C,byOrdinal=by_ord)
    if str(dest) == '-':
        print(json.dumps(geom,separators=(',',':')))
    else:
        dest.write_bytes(lzma.compress((json.dumps(proof,sort_keys=True,separators=(',',':'))+'\n').encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
