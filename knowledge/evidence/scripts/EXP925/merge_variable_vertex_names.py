"""EXP-925. Mark the vertex names proved by native face incidence."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP924' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
witness, = sources
witness_rows = json.loads(witness.read_text())
d, i = witness_rows['file'][:8], witness_rows['stream']
assert len(witness_rows['cases']) == 10 and witness_rows['feature']==651
def mark(a,z,label,*earlier_labels):
    assert a<z
    wanted[d,i,None].add((a,z,'variableFillet.vertex'+label,925,('outside',*earlier_labels)))

for q in witness_rows['cases']:
    head,ctxt,tag,p=q['wrapper']
    if head!=ctxt:
        mark(head,ctxt,'WrapperClass')
    mark(ctxt,ctxt+2,'ComponentClass')
    mark(q['bodyAtomAt'],q['bodyAtomAt']+4,'BodyAtom','topologyComponent.bodyUnknown')
    mark(q['repeatedBodyWordAt'],q['repeatedBodyWordAt']+4,'RepeatedAtomWordUnknown','topologyComponent.bodyUnknown')
    mark(tag,p,'ReferenceClass')
    mark(p,p+8,'Sentinels')
    mark(p+8,p+12,'FaceNameCount')
    mark(p+12,p+20,'PrefixWordsUnknown')
    mark(p+20,p+38,'NumericSentinels')
    assert len(q['claims'])==len(q['prediction']['faces'])==3
    for n in q['claims']:
        a=n['start']
        mark(a,a+4,'FaceNameType')
        mark(a+4,a+8,'ScopeWordUnknown')
        mark(a+8,a+12,'SourceFeatureId')
        mark(a+12,a+16,'SourceStamp','copiedNamingLink.savedSecond','topologyReference.namingSavedSecond')
        mark(a+16,a+20,'FaceRole','copiedNamingFrame.leafWordUnknown','directNameCopyFrame.contextWordUnknown')
prior = json.loads((BASE / 'EXP924' / 'counts.json').read_text())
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
