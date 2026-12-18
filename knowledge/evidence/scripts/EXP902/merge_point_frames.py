"""EXP-902. Locate the receiving frames with native vertex witnesses."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP901' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
poses, matches = sources
found = {(r['file'],r['stream'],q['archiveRecordId']) for r in json.loads(lzma.decompress(matches.read_bytes()))
         for q in r['rows'] if q['matches']['posed']['states']}
for scope in json.loads(poses.read_bytes()):
    d, i = scope['file'][:8], scope['stream']
    if len(scope['poseGroups'])!=1 or not any((scope['file'],i,o)in found for o in scope['arcOffsets']):
        continue
    p, t, kind, _, has = scope['poseGroups'][0][0]
    fields = [(t,t+24,'sketchTranslationMetres'),(t+24,t+32,'oneScalar')]
    if has:
        fields.append((t-72,t,'sketchRotation'))
    if kind!='LWDATA':
        p+=2
        fields.extend([(p,p+24,'facePlaneOriginMetres'),(p+24,p+48,'facePlaneNormal'),(p+48,p+49,'hasRotation')])
    for a,z,label in fields:
        wanted[d, i, None].add((a,z,'receivingPointPose.'+label,902,('outside',)))

prior = json.loads((BASE / 'EXP901' / 'counts.json').read_text())
ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
deltas = [{(d, i, j): r for d, i, j, r in checked(n, 'delta') if j is None}
          for n in atlas.ATLAS_DELTAS]
conflicts = defaultdict(Counter)
added, refined, rf_added = Counter(), Counter(), Counter()
explicit = 0
changes = []
for digest, (_, _, _, _, streams) in read(186, 'atlas').items():
    d = digest[:8]
    for i, (kind, size, _) in enumerate(streams):
        key = (d, i, None)
        if not (proposals := wanted.pop(key, ())):
            continue
        assert kind in ('Config-N', 'Config-N-ResolvedFeatures')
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
                if kind == 'Config-N-ResolvedFeatures':
                    rf_added[label] += n
            else:
                refined[label] += n
            explicit += n * (atlas.labelled_unknown(label)-atlas.labelled_unknown(previous))
assert not wanted
n = sum(added.values())
remaining = Counter(prior['remainingBytes'])
remaining['extracted'] -= n
keys = ('remainingDownstreamIdData', 'remainingCMgr', 'remainingVisualStates',
        'remainingExpanded', 'remainingDisplayLists')
print(json.dumps(dict(deltaSHA256=write(dest, sorted(changes)), byLabel=added, conflicts=conflicts,
                      refinedByLabel=refined, newExtractedBytes=n, refinedExtractedBytes=sum(refined.values()),
                      remainingBytes=remaining, extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
                      expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                      remainingResolvedFeatures=prior['remainingResolvedFeatures']-sum(rf_added.values()),
                      **{k: prior[k] for k in keys}), indent=2, sort_keys=True))
