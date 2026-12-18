"""EXP-945. Place the typed 3D plane and point-distance envelopes in the atlas."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP939' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
archive, = sources
groups=json.loads(archive.read_text())['rows']

def mark(d,i,a,z,label,*earlier_labels):
    assert a<z
    wanted[d[:8],i,None].add((a,z,'spatialReference.'+label,945,('outside',*earlier_labels)))

for g in groups:
    if g['source']!='original':
        continue
    d,i=g['file'],g['stream']
    for q in g['points']:
        if not q['checked']:
            continue
        a,b,v,p,z=q['start'],q['body'],q['scalar'],q['point'],q['plane']
        assert v+43==p and p<z and not any(q['shifted'])
        mark(d,i,a,b,'literalPointPlaneDistanceClass')
        mark(d,i,b,b+8,'pointPlaneDistancePrefixUnknown')
        mark(d,i,v,v+8,'leadingScalarF64Unknown')
        mark(d,i,v+8,v+11,'scalarTrailerZerosUnknown')
        mark(d,i,v+11,v+15,'scalarIdentifierWordUnknown')
        mark(d,i,v+15,p,'distancePointLeadUnknown')
        mark(d,i,p,p+2,'pointHandleClassTag')
        mark(d,i,p+2,p+4,'pointHandleSlotLE16')
        mark(d,i,p+4,z,'pointHandleSuffix')
    for q in g['planes']:
        a,b=q['start'],q['body']
        mark(d,i,a,b,'literalPlaneHandleClass')
        mark(d,i,b,b+2,'planeSelectorUnknown')
        mark(d,i,b+2,b+10,'planeHandlePrefix')
        if q.get('form')=='tuple':
            mark(d,i,b+10,q['end'],'planeHandleTupleUnknown')
    for q in g['cylinders']:
        a,b=q['start'],q['body']
        assert q['sentinel']
        mark(d,i,a,b,'literalCylinderHandleClass')
        mark(d,i,b,b+2,'cylinderSelectorUnknown')
        mark(d,i,b+2,b+6,'cylinderMinusOne')
prior = json.loads((BASE / 'EXP939' / 'counts.json').read_text())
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
