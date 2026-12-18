from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP741' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, archives, native, witness = map(Path, sys.argv[1:5])
owners = {d: (parts, rows) for d, parts, rows in json.loads(native.read_text())['rows']}
wanted = defaultdict(set)
proofs = []
for d, c, i, start, stop, expected, rows in json.loads(archives.read_text())['rows']:
    parts, evidence = owners[d]
    assert len(rows) == len(evidence) == expected
    proof = []
    used = set()
    for j, (current, item) in enumerate(zip(rows, evidence)):
        a, z, guids, keys, _ = current
        p, candidate_end, asserted_guids, native = item
        assert [a, z, guids] == [p, candidate_end, asserted_guids]
        face, = [r for r in native if r[5] == 14]
        index, lo, hi, total, label, role, pointer, node_id, attr, field = face
        assert label == 'SW_INTERNAL_BODY_NAME' and (lo, hi, total) in map(tuple, parts)
        assert (lo, pointer) not in used
        used.add((lo, pointer))
        g = guids[index]
        end = g + 76
        assert j == expected - 1 or z == end
        assert a < g < end <= z
        first = a + (18 if c == 17000 and j == 0 else 2)
        assert len(keys) == 1 and keys[0][1] == 0
        marker = keys[0][0] - 4
        assert first <= marker < marker + 4 < g
        spans = [
            (a, first, 'recordTag', ('outside',)),
            (first, marker, 'payloadUnknown', ('outside',)),
            (marker, marker+4, 'topologyWord', ('outside',)),
            (marker+4, g, 'payloadUnknown', ('outside',)),
            (g, end, 'nativeOwnerGuidCString', ('outside', 'key.string')),
        ]
        for l, h, name, allowed in spans:
            if l < h:
                wanted[d, i, None].add((l, h, 'importedFace.' + name, 742, allowed))
        other = []
        for p0 in native:
            if p0[5] == 14:
                continue
            assert p0[5] == 12 and p0[4] == label
            h = guids[p0[0]]
            assert end <= h
            wanted[d, i, None].add((h, h+76, 'importedBody.nativeOwnerGuidCString', 742, ('outside', 'key.string')))
            other.append([h, *p0[1:]])
        proof.append([a, first, marker, g, end, *face[1:], other])
    wanted[d, i, None].add((start-4, start, 'importedFaceTable.recordCount', 742, ('outside',)))
    proofs.append([d, i, c, expected, start, stop, parts, proof])

prior = json.loads((BASE / 'EXP741' / 'counts.json').read_text())
ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
deltas = [{(d, i, j): r for d, i, j, r in checked(n, 'delta') if j is None}
          for n in atlas.ATLAS_DELTAS]
conflicts = defaultdict(Counter)
added, refined = Counter(), Counter()
explicit = 0
changes = []
for digest, (_, _, _, _, streams) in read(186, 'atlas').items():
    d = digest[:8]
    for i, (kind, size, _) in enumerate(streams):
        key = (d, i, None)
        if not (proposals := wanted.pop(key, ())):
            continue
        assert kind == 'Config-N-ResolvedFeatures'
        rr = ledger[d, i]
        for data in deltas:
            if patch := data.get(key):
                rr = merge(rr, patch, size)
        clip = plan(rr, proposals, conflicts)
        if clip:
            changes.append([d, i, None, clip])
        for a, z, label, _, previous in clip:
            n = z-a
            if previous == 'outside':
                added[label] += n
            else:
                refined[label] += n
            explicit += n * (atlas.labelled_unknown(label)-atlas.labelled_unknown(previous))
assert not wanted
n = sum(added.values())
remaining = Counter(prior['remainingBytes'])
remaining['extracted'] -= n
keys = ('remainingDownstreamIdData', 'remainingCMgr', 'remainingVisualStates',
        'remainingExpanded', 'remainingDisplayLists')
witness.write_text(json.dumps(sorted(proofs), indent=2) + '\n')
print(json.dumps(dict(deltaSHA256=write(dest, sorted(changes)), byLabel=added, conflicts=conflicts,
                      refinedByLabel=refined, newExtractedBytes=n, refinedExtractedBytes=sum(refined.values()),
                      remainingBytes=remaining, extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
                      expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                      remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                      **{k: prior[k] for k in keys}), indent=2, sort_keys=True))
