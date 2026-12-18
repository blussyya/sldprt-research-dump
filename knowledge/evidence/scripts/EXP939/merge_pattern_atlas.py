"""EXP-939. Add the measured pattern inputs and literal mirror reference words."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP932' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
pattern,mirror,native = [json.loads(p.read_text()) for p in sources]
assert pattern['owner']==914 and len(pattern['out'])==7
assert native['owner']==919 and len(native['faces'])==32

def mark(d,i,a,z,label,*earlier_labels):
    assert a<z
    wanted[d[:8],i,None].add((a,z,label,939,('outside',*earlier_labels)))

d=pattern['file']
q=pattern['fieldOffsets']
mark(d,7,q['D1'],q['D1']+4,'curvePattern.instanceCountLE32','numberDimension.integerValue')
mark(d,7,q['D3'],q['D3']+8,'curvePattern.straightSpacingMetresLE64')
a=pattern['directionOffset']
mark(d,7,a,a+24,'curvePattern.straightUnitDirectionLE64x3')

for r in mirror['rows']:
    d,i,node,p=r['file'],r['stream'],r['node'],r['word']
    mark(d,i,node-23,node,'mirrorPattern.literalClass')
    label='planeWordMatchesLightweightIdLE32' if r['found'] else 'unresolvedReferenceWordUnknown'
    mark(d,i,p,p+4,'mirrorPattern.'+label,'featureNode.tailUnknown')
    mark(d,i,p-18,p-14,'mirrorPattern.minusOneF32Unknown','featureNode.tailUnknown')
    mark(d,i,p-14,p,'mirrorPattern.headerZerosUnknown','featureNode.tailUnknown')
    mark(d,i,p+4,p+10,'mirrorPattern.referenceTrailerZerosUnknown','featureNode.tailUnknown')
    mark(d,i,p+10,p+12,'mirrorPattern.referenceTrailerFFFFUnknown','featureNode.tailUnknown')
d,p=native['file'],native['planeWord']
mark(d,7,p,p+4,'mirrorPattern.verifiedReflectionPlaneIdLE32','featureNode.tailUnknown')
prior = json.loads((BASE / 'EXP932' / 'counts.json').read_text())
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
