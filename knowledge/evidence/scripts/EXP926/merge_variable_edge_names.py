"""EXP-926. Mark the verified edge and endpoint face names in the counted list."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP925' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
witness, = sources
witness_rows = json.loads(witness.read_text())
d, i = witness_rows['file'][:8], witness_rows['stream']
assert witness_rows['owner']==651 and len(witness_rows['results'])==5 and witness_rows['vertexCount']==10

def mark(a,z,label,*earlier_labels):
    assert a<z
    wanted[d,i,None].add((a,z,'variableFillet.edge'+label,926,('outside',*earlier_labels)))

for p,label in [(witness_rows['edgeList'],'DimensionList'),(witness_rows['vertexList'],'NextVertexList')]:
    mark(p,p+2,label+'Tag')
    mark(p+2,p+4,label+'Count')
for r in witness_rows['results']:
    q=r['record']
    assert len(q['names'])==4 and len(r['proof']['vertices'])==2
    mark(q['record'],q['body'],'DimensionClass')
    a=q['body']+11
    mark(a,a+4,'BodyAtom','topologyComponent.bodyUnknown')
    mark(a+4,a+8,'RepeatedAtomWordUnknown','topologyComponent.bodyUnknown')
    for i0,n in enumerate(q['names']):
        prefix='SideFace' if i0<2 else 'EndFace'
        a=n['start']
        mark(a,a+4,prefix+'NameType')
        mark(a+4,a+8,prefix+'ScopeWordUnknown')
        mark(a+8,a+12,prefix+'SourceFeatureId')
        mark(a+12,a+16,prefix+'SourceStamp','copiedNamingLink.savedSecond','topologyReference.namingSavedSecond')
        mark(a+16,a+20,prefix+'Role','copiedNamingFrame.leafWordUnknown','directNameCopyFrame.contextWordUnknown')
prior = json.loads((BASE / 'EXP925' / 'counts.json').read_text())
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
