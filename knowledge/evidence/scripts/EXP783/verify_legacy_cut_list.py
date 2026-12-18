from collections import Counter
import gzip
import json
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 551)]
from arrays import inputs
from cut_list_properties import reference, walk

root, maps, replay, native = sys.argv[1:5]
replays = {r['name']: r for r in json.load(open(replay))['rows']}
native_rows = {r[2]: r[3:] for r in json.load(open(native))['rows']}
with gzip.open(BASE / 'EXP179' / 'ranges.json.gz') as f:
    atoms = {i: rows for d, i, rows in json.load(f) if d[:8] == '300f9732'}
D = '300f9732'
C = Counter()
out, fields = [], []
comparison = {}


def add(i, a, z, k):
    fields.append([D, i, a, z, k])


for f in inputs(Path(root), Path(maps)):
    if f['sha'][:8] != D:
        continue
    names = {s['name']: s for s in f['streams']}
    for cfg, r in sorted(replays.items()):
        config, s = names[cfg], names[cfg + '-ResolvedFeatures']
        b, i = s['data'], s['id']
        [start, end, words, prop, pn, props, owner, owner_end,
         source, saved, tail, child_end] = r['cutList']
        n, = struct.unpack_from('<I', b, start)
        assert n == 7 and tuple(words) == struct.unpack_from('<7I', b, start + 4)
        assert end == start + 4 + 4 * n and prop == end + 26
        w = walk(b, prop + 4, pn)
        assert w is not None and len(w) == len(props) == 16
        refs = [reference(x[2][2]) for x in w]
        exact_names = [u for v, u in zip(w, refs) if u is not None and v[0][2] == u[0]]
        assert len(exact_names) == 15 and len({y for x, y in exact_names}) == 2
        assert all(p[0][0] == q[0] and p[3][1] == q[1] for p, q in zip(w, props))
        assert struct.unpack_from('<II', b, owner_end - 8) == (source, saved)
        assert r['link'][5:7] == [source, saved]
        assert r['top'][-1][1] == 7128 and owner < owner_end == tail < child_end
        footer, z, item, env = r['bodyFolderSuffix']
        assert struct.unpack_from('<HH', b, footer) == (item, env) and z == 7128
        assert r['header'][5][1][0] == (198 if cfg.endswith('0') else 195)
        stored = {x[3] for x in atoms[config['id']] if x[2] == 'atom'}
        assert set(words) < stored
        src, states = native_rows[cfg]
        assert src == words and states[0][0] == 'final'
        final = states[0][2]
        assert final == [111] and not set(final).intersection(words)
        order, matches, selected = [], [], {}
        for phase, stage, ids, matched in states[1:]:
            got = [(k, h) for k, h in matched if h]
            if got:
                assert phase == 'main' and len(got) == 1
                k, h = got[0]
                assert len(h) == 1 and k not in selected
                ptr, body_type, attr, modifier, faces, vertices, signatures = h[0]
                assert body_type == 1 and faces == len(signatures[0]) and vertices
                order.append(k)
                selected[k] = [modifier, faces, vertices, signatures]
                matches.append([k, stage, ptr, attr, modifier, faces, len(vertices)])
        assert order == words and selected[101][0] == source
        assert not any({k + d for k in words}.issubset(stored) for d in (-1, 1))
        for shift in (-2, 2):
            test = struct.unpack_from('<7I', b, start + 4 + shift)
            C['shiftedWordArrays'] += test == tuple(words)
        C['checkedListMembers'] += n
        C['properties'] += pn
        C['propertyNamesMatchExpression'] += len(exact_names)
        C['distinctExpressionTargets'] += len({y for x, y in exact_names})
        C['nativeStates'] += len(states)
        C['completeSolidFolders'] += 1
        comparison[cfg] = selected
        for field in ((start, start + 4, 'cutListBody.memberCount'),
                      (start + 4, end, 'cutListBody.earlierAtomIDs'),
                      (owner_end - 8, owner_end - 4, 'cutListBody.sourceFeature'),
                      (owner_end - 4, owner_end, 'cutListBody.sourceSavedSecond'),
                      (footer, footer + 2, 'cutListBody.folderCutListRef'),
                      (footer + 2, z, 'cutListBody.folderEnvironmentRef')):
            add(i, *field)
        out.append([D, i, cfg, start, end, prop, pn, owner, owner_end, source, saved,
                    footer, item, env, final, matches, r['surfaceRefs']])

cross = []
A, B = [comparison[f'Config-{i}'] for i in (0, 1)]
assert set(A) == set(B)
for atom_id, (source, faces, vertices, signatures) in sorted(A.items()):
    other, num_faces, points, rings = B[atom_id]
    actual = sorted(struct.pack('<3d', *p) for p in vertices)
    expected = sorted(struct.pack('<3d', *p) for p in points)
    assert actual == expected and source == other and faces == num_faces
    assert signatures[0] == rings[0] and signatures[0] not in (rings[1], rings[2])
    C['exactVertexTriples'] += len(actual)
    C['sameOrientedFaceRings'] += faces
    C['shiftedWholeBodies'] += signatures[0] == rings[1]
    C['reversedWholeBodies'] += signatures[0] == rings[2]
    assert len(signatures[3]) == faces and signatures[3] == rings[3]
    assert signatures[5] == rings[5] == []
    types = dict(signatures[4])
    assert types == dict(rings[4]) and set(types).issubset({30, 31, 50, 51, 133})
    for t, n in types.items():
        C['exactType' + str(t)] += n
    C['sameAnalyticFaceSignatures'] += faces
    cross.append([atom_id, source, faces, len(actual), sorted(types.items())])
assert C['checkedListMembers'] == 14 and C['exactVertexTriples'] == 336
assert C['sameOrientedFaceRings'] == 246 and not C['shiftedWordArrays']
print(json.dumps(dict(rows=out, fields=sorted(fields), counts=C, crossConfig=cross),
                 indent=2, sort_keys=True))
