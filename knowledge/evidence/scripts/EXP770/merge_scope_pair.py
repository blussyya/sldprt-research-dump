from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP769' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, evidence = map(Path, sys.argv[1:3])
wanted = defaultdict(set)
sample=json.loads(evidence.read_text())
def add(d,i,a,z,label):
    assert a<z
    wanted[d,i,None].add((a,z,'matrixIndexHelper.'+label,770,('outside',)))

for at,start,end,x,y,face,words,_old,_new in sample['bodyScopes']:
    assert y==words[0]==127 and x in (127,132)
    d,i='4803f393',sample['stream']
    add(d,i,at,at+2,'bodyClassTag')
    add(d,i,at+2,at+4,'componentClassTag')
    add(d,i,start+7,start+11,'scopeAtomId')
    add(d,i,start+11,start+15,'sharedAtomId')
    add(d,i,end,end+2,'bodyFaceReferenceUnknown')
    add(d,i,end+2,end+6,'bodyScopeCount')
    add(d,i,end+6,end+10,'bodyScopeAtomId')

prior = json.loads((BASE / 'EXP769' / 'counts.json').read_text())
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
print(json.dumps(dict(deltaSHA256=write(dest, sorted(changes)), byLabel=added, conflicts=conflicts,
                      refinedByLabel=refined, newExtractedBytes=n, refinedExtractedBytes=sum(refined.values()),
                      remainingBytes=remaining, extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
                      expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                      remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                      **{k: prior[k] for k in keys}), indent=2, sort_keys=True))
