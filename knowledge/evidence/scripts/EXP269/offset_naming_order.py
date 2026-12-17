"""EXP-269. Compare ordered edge naming with the two extrusion references."""
import gzip
import hashlib
import itertools
import json
import lzma
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 192, 203)]
from arrays import arrays, u32
from feature_nodes import inputs
from virtual import recover


def read(exp, xz=False):
    folder = BASE/f'EXP{exp}'
    raw = (lzma if xz else gzip).decompress(
        (folder/('ranges.json.xz' if xz else 'ranges.json.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest() == json.loads(
        (folder/'counts.json').read_text())['rangesSHA256']
    return json.loads(raw)


def keys(b, rs):
    return [(feature, u32(b, a+16)) for a, feature in rs]


def variants(b, code, rels):
    tags = sorted({t for r in rels for t, _, _ in r[-1]})
    if len(tags) != 2:
        return
    native = list(arrays(b, code))
    extra, _ = recover(b, code, native)
    for a, z, points, lines, arcs, _ in sorted([*native, *(r for r, _, _ in extra)],
                                                key=lambda r: r[0]):
        for families in itertools.permutations(((1, lines), (2, arcs))):
            roles = dict(zip(tags, families))
            pairs = []
            for rel in rels:
                entity = []
                for tag, slot, _ in rel[-1]:
                    k, rr = roles[tag]
                    if slot >= len(rr):
                        break
                    rec = rr[slot]
                    pts = list(struct.unpack_from('<HH', b, rec[3]))
                    if k == 2:
                        pts.append(struct.unpack_from('<H', b, rec[2])[0])
                    if not all(p < len(points) for p in pts):
                        break
                    entity.append([k, slot, u32(b, rec[1]+4), pts])
                if len(entity) != 2 or entity[0][-1] != entity[1][-1]:
                    break
                pairs.append(entity)
            else:
                yield a, z, pairs, {tag: k for tag, (k, _) in roles.items()}


def main(root, maps, dest):
    all_naming = read(268)
    all_edges = read(265)
    all_relations = read(259, xz=True)
    C = Counter()
    confirmed = []
    fields = []
    for f in inputs(root, maps):
        d = f['sha']
        for s in f['streams']:
            i, b = s['id'], s['data']
            edges = [r for r in all_edges if r[:2] == [d, i]]
            if not edges:
                continue
            for _, _, code, a, z, edge in edges:
                n = len(edge)
                candidate_faces = [r for r in all_naming if r[:2] == [d, i] and len(r[-1]) == n+1]
                if len(candidate_faces) < 2:
                    continue
                edge_keys = [keys(b, r[-1]) for r in edge]
                common = {v[0] for v in edge_keys}
                if len(common) != 1:
                    continue
                pivot, = common
                face_keys = [keys(b, r[-1]) for r in candidate_faces]
                if any(v[0] != pivot for v in face_keys):
                    continue
                assert all(len(r) == 4 for r in edge_keys)
                main_keys = [v[1] for v in edge_keys]
                if len(set(main_keys)) != n:
                    continue
                assert all(len(v) == n+1 and set(v[1:]) == set(main_keys) for v in face_keys)
                relations = []
                for rel in all_relations:
                    if rel[:2] != [d, i]:
                        continue
                    offsets = [x for x in rel[7] if x[2] == 16]
                    fits = [x for x in rel[7] if x[2] == 60]
                    if len(offsets) == n and len(fits) == n:
                        relations.append((offsets, fits))
                [(offsets, fits)] = relations
                [(first, last, endpoints, role)] = list(variants(b, code, offsets))
                targets = {tuple(x[-1][1][:2]): x[0] for x in fits}
                assert len(targets) == n
                mapped = [[v[1][0], v[1][1]] for v in edge_keys]
                indexed = [v[1] for v in mapped]
                feature, = {v[0] for v in mapped}
                assert sorted(indexed) == list(range(1, n+1))
                C['countedEdgeLists'] += 1
                C['faceNamingSequences'] += len(face_keys)
                C['matchingFaceOrdinalsAsStored'] += sum(
                    x == y for row in face_keys for x, y in zip(main_keys, row[1:]))
                C['matchingFaceOrdinalsRotatedOne'] += sum(
                    x == y for row in face_keys for x, y in zip(main_keys, row[2:]+row[1:2]))
                C['matchingFaceOrdinalsReversed'] += sum(
                    x == y for row in face_keys for x, y in zip(main_keys, reversed(row[1:])))
                C['previousOrdinalInThirdRow'] += sum(
                    k[2] == (feature, (k[1][1]-2)%n+1) for k in edge_keys)
                C['nextOrdinalInFourthRow'] += sum(
                    k[3] == (feature, k[1][1]%n+1) for k in edge_keys)
                C['edgeOrdinalsContiguous'] += sum(
                    b0 == a0%n+1 for a0, b0 in zip(indexed, indexed[1:]+indexed[:1]))
                C['pairedHandlesWithEqualPointSlots'] += len(endpoints)
                C['resolvedArcPairs'] += sum(v[0][0] == 2 for v in endpoints)
                C['targetHandlesMatchingFitSpline'] += sum(
                    tuple(r[-1][1][:2]) in targets for r in offsets)
                C['rotatedFitMapRetainsSameRelationOrder'] += sum(
                    tuple(r[-1][1][:2]) == tuple(fits[(j+1)%n][-1][1][:2]) for j, r in enumerate(offsets))
                confirmed.append([d, i, code, [a, z], [first, last], role,
                                  [r[3] for r in candidate_faces],
                                  [[row[0], rel[0], targets[tuple(rel[-1][1][:2])],
                                    uv, bit] for row, rel, uv, bit in
                                   zip(edge, offsets, mapped, endpoints)]])
                for r in edge:
                    for pos, _ in r[-1]:
                        fields.append([d, i, pos+16, pos+20, 'externalEdgeOrdinal'])
                for rf in candidate_faces:
                    for j, (pos, _) in enumerate(rf[-1]):
                        fields.append([d, i, pos+16, pos+20,
                                       'commonOrdinal' if j == 0 else 'externalFaceOrdinal'])
    raw = json.dumps(dict(matches=confirmed, fields=sorted(fields)), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(counts=C, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
