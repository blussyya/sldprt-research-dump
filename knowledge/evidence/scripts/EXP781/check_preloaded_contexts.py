from collections import Counter
import gzip
import json
import re
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 191, 203, 330)]
from arrays import inputs
from external_document_spans import declaration, read
from feature_nodes import xml
from manager import headers, manager

root, maps, replay = sys.argv[1:4]
R = {(r[0], r[1]): r for r in json.load(open(replay))['rows'] if r[7]}
digests = {k[0] for k in R}
with gzip.open(BASE / 'EXP318' / 'ranges.json.gz') as f:
    links = {(d[:8], i): (increments, ids)
             for d, i, c, increments, ids in json.load(f) if d[:8] in digests}
counts = Counter()
out = []
fields = []
for f in inputs(Path(root), Path(maps)):
    d, code = f['sha'][:8], f['version']
    if d not in digests:
        continue
    S = {s['type']: s for s in f['streams']}
    by_name = {s['name']: s for s in f['streams']}
    H = {r[4]: [r[3], r[6]] for r in headers(S['CMgrHdr2']['data'], code)[0]}
    M = {r[3]: r[4] for r in manager(S['CMgr']['data'])}
    K = {int(n.get('id')) for n in xml(S.get('KeyWords', S.get('KeyWords__ZLB'))) if n.get('id')}
    for s in f['streams']:
        i, b, cfg = s['id'], s['data'], s['name']
        if s['type'] != 'Config-N' or (c := R.pop((d, cfg), None)) is None:
            continue
        _, _, size, first, end, high, _, values, classes, beginnings, _ = c
        assert len(b) == size and end <= size and high <= first
        match = int(re.search(r'Config-(\d+)$', cfg)[1])
        rf = by_name[cfg + '-ResolvedFeatures']
        B = rf['data']
        assert first == struct.unpack_from('<I', B)[0]
        tags = {j for j, role in classes if role == 'moFR_c'}
        assert len(tags) == 1 and next(iter(tags)) < first
        assert [beginnings[1], 'moNodeName_c'] in classes
        assert [beginnings[2], 'moUnitComponent_c'] in classes or d == '4803f393' and beginnings[2] is None
        assert len(values) == 1
        doc, a, z, text, handles, both, part = values[0]
        dec = declaration('moExtObject_c')
        assert a < z <= end and doc < high and b.startswith(dec, a)
        hh, labels, _, _, p, q, saved = read(b, a + len(dec), code)
        assert q + 12 == z and saved == text and len(labels) == len(handles) == 2
        assert all(kind == 'moCStringHandle_c' and same for kind, same, _ in handles)
        assert both and part
        hmatch = sorted(j for j, (_, t) in H.items() if t == text)
        mmatch = sorted(j for j, t in M.items() if t == text)
        same_config = hmatch == mmatch == [match]
        counts['verifiedDocuments'] += 1
        counts['sameConfigDocuments'] += same_config
        counts['absentConfigDocuments'] += not hmatch and not mmatch
        counts['sameConfigAndActiveDocuments'] += same_config and H[match][0] == 1
        pos = 0
        kept = []
        distinct = set()
        unresolved = Counter()
        offsets, ids = links.pop((d, rf['id']))
        for increment, feature in zip(offsets, ids, strict=True):
            pos += increment
            tag, ref, fid, stamp = struct.unpack_from('<HHII', B, pos)
            assert feature == fid and feature in K
            if (tag & 0x7fff) not in tags or not tag & 0x8000:
                counts['otherClass'] += 1
                continue
            if ref != doc:
                unresolved[ref < first] += 1
                continue
            counts['liveReferences'] += 1
            counts['sameConfigReferences'] += same_config
            counts['absentConfigReferences'] += not hmatch and not mmatch
            counts['sameConfigAndActiveReferences'] += same_config and H[match][0] == 1
            for shift in (-2, 2):
                counts['shiftedFullTupleMatches'] += struct.unpack_from('<HHII', B, pos + shift) == (tag, ref, fid, stamp)
            distinct.add(fid)
            kept.append(pos)
            fields.append([d, rf['id'], pos + 2, pos + 4,
                           'owningConfigDocumentRef' if same_config else 'savedContextDocumentRef'])
        assert kept
        counts['unprovedDocumentRefs'] += sum(unresolved.values())
        out.append([d, i, rf['id'], code, first, match, doc, a, z, hmatch, mmatch,
                    bool(H[match][0]), len(distinct), kept, unresolved[True], unresolved[False]])
assert not R and not links
assert counts['liveReferences'] == 11163 and counts['sameConfigReferences'] == 9438
assert counts['shiftedFullTupleMatches'] == 0
print(json.dumps(dict(counts=counts, rows=sorted(out), fields=sorted(fields)),
                 indent=2, sort_keys=True))
