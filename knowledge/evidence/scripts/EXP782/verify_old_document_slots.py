from collections import Counter
import gzip
import json
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 191, 203, 330)]
from arrays import inputs
from external_document_spans import declaration, read, simple_name
from feature_nodes import xml
from manager import headers, manager

root, maps, replay = sys.argv[1:4]
R = {r['name']: r for r in json.load(open(replay))['rows']}
with gzip.open(BASE / 'EXP179' / 'ranges.json.gz') as f:
    atom_map = {(d[:8], i): rows for d, i, rows in json.load(f) if d[:8] == '300f9732'}
with gzip.open(BASE / 'EXP318' / 'ranges.json.gz') as f:
    sources = {i: (a, ids) for d, i, c, a, ids in json.load(f) if d[:8] == '300f9732'}
with (BASE / 'EXP777' / 'verified-curve-slots.json').open() as f:
    curves = {r[1]: r[5] for r in json.load(f)['rows'] if r[0] == '300f9732'}
fields = []
out = []
C = Counter()
D = '300f9732'


def add(i, a, z, role):
    fields.append([D, i, a, z, role])


for f in inputs(Path(root), Path(maps)):
    if f['sha'][:8] != D:
        continue
    assert f['version'] == 7000
    S = {s['type']: s for s in f['streams']}
    by_name = {s['name']: s for s in f['streams']}
    H = {r[4]: (r[3], r[6]) for r in headers(S['CMgrHdr2']['data'], 7000)[0]}
    M = {r[3]: r[4] for r in manager(S['CMgr']['data'])}
    K = {int(n.get('id')) for n in xml(S.get('KeyWords', S.get('KeyWords__ZLB'))) if n.get('id')}
    for name, r in sorted(R.items()):
        b = by_name[name]['data']
        i = by_name[name]['id']
        s = by_name[name + '-ResolvedFeatures']
        B, j = s['data'], s['id']
        cfg = int(name[-1])
        assert len(b) == r['size'] == r['configEnd'] and len(r['top']) == 7
        assert r['featureCount'] == struct.unpack_from('<H', B)[0] == 35
        assert b.startswith(declaration('moPart_c'))
        assert r['next'] == (319 if cfg == 0 else 316)
        assert all(x[4] in K for x in r['top'])
        logs, _, _, _, list_idx, docs, empty = r['header']
        header = logs + 8
        dec = declaration('moExtObjectList_c')
        assert b.startswith(dec, header)
        assert struct.unpack_from('<H', b, header + len(dec))[0] == 1
        add(i, header, header + len(dec), 'legacyConfig.documentListDeclaration')
        add(i, header + len(dec), header + len(dec) + 2, 'legacyConfig.documentListCount')
        add(i, empty[0], empty[0] + 2, 'legacyConfig.headerTailListTag')
        add(i, empty[0] + 2, empty[1], 'legacyConfig.headerTailListCount')
        assert empty[3] == 0
        C['physicalConfigBytesReplayed'] += len(b)
        for k, (idx, a, z, p, q, stored, slots) in enumerate(docs):
            tag_width = 2 if k else len(declaration('moExtObject_c'))
            h, labels, _, _, w, v, text = read(b, a + tag_width, 7000)
            assert len(h) == len(labels) == 2
            assert (w, v, text) == (p, q, stored) and q + 12 == z
            if k == 1:
                assert all(simple_name(x) == simple_name(r['partTitle']) for x in labels)
                assert H[cfg][1] == M[cfg] == text
                C['headerCurrentContexts'] += 1
            else:
                assert not text
            add(i, a, a + tag_width, 'legacyConfig.documentClassTag')
            add(i, p, q, 'legacyConfig.savedDocumentConfig')
        atom = r['atom']
        saved = atom_map[D, i]
        want_atoms = {(v[0], v[3]) for v in saved if v[2] == 'atom'}
        want_ghosts = {row[3] for row in saved if row[2] == 'ghost'}
        assert want_atoms == {(a, n) for _, a, n, _, _ in atom[8]}
        assert want_ghosts == {q[0] for q in atom[9]}
        C['checkedAtoms'] += len(want_atoms)
        C['checkedGhosts'] += len(want_ghosts)
        C['modelViews'] += len(r['views'][-1])
        C['annotationViews'] += len(r['annotations'][-1])
        C['environmentLights'] += len(r['env'][-1])
        assert r['last'][1] == len(b)
        rule = r['link']
        _, _, a, parent, end, src, stamp, da, dz, slot, text, hh = rule
        tag = 0x8000 | r['localTag']
        assert r['localTag'] == parent - 1 and slot == parent + 1
        assert B.startswith(declaration('moFR_c'), a)
        assert struct.unpack_from('<II', B, dz) == (src, stamp) and dz + 8 == end
        assert src in K
        _, current_a, _, _, _, _, current_handles = docs[1]
        assert [k for k, c in hh] == [k for k, c, t in current_handles]
        assert all(c == 'moCStringHandle_c' for k, c in hh)
        assert all(simple_name(t) == simple_name(r['partTitle']) for _, _, t in current_handles)
        handles, _, _, _, p, q, text2 = read(B, da + 2, 7000)
        assert text == text2 and (p, q) == tuple(r['localConfig'])
        assert q + 12 == dz and len(handles) == 2 and all(len(s) == 2 for s in handles)
        h = [n for n, (_, x) in H.items() if x == text]
        m = [n for n, x in M.items() if x == text]
        assert h == m == [0]
        arole = 'owningConfigDocumentRef' if cfg == 0 else 'otherConfigDocumentRef'
        add(j, a, da, 'legacyFeature.localDocumentParentClass')
        add(j, da, da + 2, 'legacyFeature.localDocumentClassTag')
        add(j, da + 2, da + 6, 'legacyFeature.currentPathTitleRefs')
        add(j, p, q, 'legacyFeature.savedDocumentConfig')
        add(j, dz, dz + 4, 'legacyFeature.documentSourceFeature')
        add(j, dz + 4, dz + 8, 'legacyFeature.documentSourceSavedSecond')
        p = 0
        copied = []
        allowed = set()
        for step, fid in zip(*sources[j], strict=True):
            p += step
            t, dn, n, x = struct.unpack_from('<HHII', B, p)
            assert (t, dn, n) == (tag, slot, fid) and n in K
            allowed.add(p)
            add(j, p + 2, p + 4, 'copiedNamingLink.' + arole)
            C['shiftedWholeTupleMatches'] += sum(
                struct.unpack_from('<HHII', B, p + shift) == (t, dn, n, x) for shift in (-2, 2))
            copied.append(p)
        picked = []
        for a, _, _, _, ordinal, _, _, kind, *_ in curves[j]:
            if kind != 'linked':
                continue
            p = a + 139
            t, dn, n, x = struct.unpack_from('<HHII', B, p)
            assert (t, dn) == (tag, slot) and n in K
            if p not in allowed:
                add(j, p + 2, p + 4, 'profile3d.' + arole)
            C['shiftedWholeTupleMatches'] += sum(
                struct.unpack_from('<HHII', B, p + shift) == (t, dn, n, x) for shift in (-2, 2))
            picked.append([ordinal, p, n, x, p in allowed])
        C['knownCopiedLinks'] += len(copied)
        C['knownSpatialCurveLinks'] += len(picked)
        C['spatialAndCopiedOverlap'] += sum(z[4] for z in picked)
        C['sameOwningContextCopiedLinks' if cfg == 0 else 'otherOwningContextCopiedLinks'] += len(copied)
        out.append(dict(configStream=i, featureStream=j, config=cfg, physicalEnd=len(b),
                        firstFeatureIndex=r['next'], firstFeatures=r['top'],
                        docSlots=[v[0] for v in docs], currentHeaderDocument=current_a,
                        localDocument=slot, storedConfigId=h[0], ownerContext=cfg == h[0],
                        firstLocalRef=[rule[2], da, dz, src, stamp],
                        copiedOffsets=copied, spatialCurveLinks=picked,
                        atoms=atom[8], ghostIds=sorted(want_ghosts), modelViews=r['views'][-1],
                        annotationViews=r['annotations'][-1]))
assert C['physicalConfigBytesReplayed'] == 60310 and C['checkedAtoms'] == 20
assert C['checkedGhosts'] == 12 and C['knownCopiedLinks'] == 612
assert C['knownSpatialCurveLinks'] == 16 and not C['shiftedWholeTupleMatches']
print(json.dumps(dict(counts=C, rows=out, fields=sorted(set(map(tuple, fields)))),
                 sort_keys=True, indent=2))
