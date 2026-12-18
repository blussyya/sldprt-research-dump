from collections import Counter
import json
import re
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 191, 203, 330)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml
from manager import headers, manager
from external_document_spans import read

root, maps, documents, edges, curves, old_matches = sys.argv[1:7]
c = json.load(open(curves))['rows']
legacy = {(r[0], r[1]): r[-1] for r in c if r[2] == 7000}
modern = {(r[0], r[1]): r[-1][0][0] for r in c if r[2] == 18000}
N = {(r[0], r[1]): r for r in json.load(open(edges))['rows']}
docs = {(r[0], r[1]): r for r in json.load(open(documents))['rows']}
old = {(r[0], r[1]): r[-1] for r in json.load(open(old_matches))['rows'] if r[2] == 7000}
stats = Counter()
fields = []
rows = []
older = []


def u16(b, a):
    return struct.unpack_from('<H', b, a)[0]


def put(d, i, a, z, label):
    fields.append([d, i, a, z, label])


for f in inputs(Path(root), Path(maps)):
    d, code = f['sha'][:8], f['version']
    if d not in ('300f9732', 'c613782b'):
        continue
    streams = {s['type']: s for s in f['streams']}
    key = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
    ids = {(int(n.get('id')), n.get('Name')): n.tag
           for n in xml(key) if n.get('id') and n.get('Name')}
    if code == 18000:
        H = {r[4]: r[6] for r in headers(streams['CMgrHdr2']['data'], code)[0]}
        M = {r[3]: r[4] for r in manager(streams['CMgr']['data'])}
    for s in f['streams']:
        i, b = s['id'], s['data']
        k = d, i
        if k in legacy:
            ms = {r[2]: r[5] for r in old.pop(k)}
            for a, _, _, kind, j, _ in legacy.pop(k):
                if kind != 'linked':
                    continue
                x, y = struct.unpack_from('<2I', b, a + 58)
                ns = sorted({r[1] for p in ms[j] for r in p[3]})
                assert x == y == 110 and ns and x not in ns
                older.append([d, i, a, j, x, ns])
            continue
        if k not in modern:
            continue
        a = modern.pop(k)
        stem = s['name'].removesuffix('-ResolvedFeatures')
        cfg = int(re.search(r'Config-(\d+)$', stem)[1])
        C = docs.pop((d, stem))
        [class65, _, class67, obj68], copies, local = C[-3:]
        assert class65 == [65, 'moFR_c', None] and class67 == [67, 'moExtObject_c', None]
        assert obj68 == [68, None, 'moExtObject_c']
        context = C[8][0]
        assert context[:3] == [68, 'moExtObject_c', 4053] and all(q[2] for q in context[5])
        original_context = [j for j, n in H.items() if n == context[4]]
        assert not original_context and context[4] not in M.values() and context[4]
        stats['preloadedSavedContextNotInManagers'] += 1
        if local:
            assert cfg == 2 and not copies
            start, end, source, second, obj_start, obj_end, saved, handles, same, refs, copies = local
            assert handles == ['moCStringHandle_c'] * 2 and all(same) and refs == [70, 71]
            assert a + obj_start == a + start + 2 and u16(b, a + obj_start) == 0x8043
            names, _, _, _, config_start, config_end, config = read(b, a + obj_start + 2, code)
            assert [u16(b, h[0]) for h in names] == refs
            assert config == saved and config != context[4]
            assert config and config not in H.values() and config not in M.values()
            assert config_end + 16 == a + obj_end and b[a + obj_end - 4:a + obj_end] == bytes(4)
            assert u16(b, a + start) == 0x8041
            assert struct.unpack_from('<II', b, a + obj_end) == (source, second)
            assert a + obj_end + 8 == a + end
            put(d, i, a + start, a + start + 2, 'featureLinkTag')
            put(d, i, a + obj_start, a + obj_start + 2, 'documentClassTag')
            put(d, i, a + obj_start + 2, a + obj_start + 6, 'preloadedPathTitleRefs')
            put(d, i, config_start, config_end, 'savedConfigurationString')
            put(d, i, a + obj_end, a + obj_end + 4, 'sourceFeature')
            put(d, i, a + obj_end + 4, a + obj_end + 8, 'sourceSavedSecond')
            ref = 3127
            stats['inlineDocuments'] += 1
            stats['inlineSavedContextNotInManagers'] += 1
        else:
            assert cfg in (0, 1, 3)
            ref, source, second = 68, copies[0][1], copies[0][2]
        assert source == 57
        prior = [(r[0], r[2]) for r in candidates(b, features_tag(b))
                 if r[0] < a and r[2] == source and ids.get((r[2], r[3])) == 'Extrusion']
        assert len(prior) == 1
        offsets = []
        for rel, feature, stamp in copies:
            p = a + rel
            assert struct.unpack_from('<HHII', b, p) == (0x8041, ref, source, second)
            assert feature == source and stamp == second
            for shift in (-2, 2):
                stats['shiftedReferenceMatches'] += u16(b, p + 2 + shift) == ref
            offsets.append(p)
            put(d, i, p, p + 2, 'featureLinkTag')
            put(d, i, p + 2, p + 4, 'documentObjectReference')
            put(d, i, p + 4, p + 8, 'sourceFeature')
            put(d, i, p + 8, p + 12, 'sourceSavedSecond')
        stats['checkedShortLinks'] += len(offsets)
        tests = N.pop(k)[-1]
        assert len(tests) == 1
        wins = []
        for part, state, level, trims in tests[0][5]:
            for ptr, edge_id, owner, bodies in trims:
                for entity, t, attrs in bodies:
                    pairs = dict(attrs)
                    if t != 12 or pairs.get('LAST_BODY_MODIFYING_FEATURE_ID') != [source]:
                        continue
                    assert state != 'final' and pairs.get('ATOM_ID_2001') == [101]
                    wins.append([part, state, level, ptr, edge_id, owner, entity])
        assert len(wins) == 1 and wins[0][5] == wins[0][6] and wins[0][4] == 110
        assert struct.unpack_from('<2I', b, a + 58) == (110, 110)
        stats['curvesWithNamedEarlierBody'] += 1
        rows.append([d, i, cfg, a, source, prior[0][0], ref, offsets, wins])
assert not modern and not N and not docs and not old and not legacy
assert len(older) == 16 and stats['shiftedReferenceMatches'] == 0
print(json.dumps(dict(rows=sorted(rows), legacy=sorted(older),
                      fields=sorted(fields), counts=stats), sort_keys=True, indent=2))
