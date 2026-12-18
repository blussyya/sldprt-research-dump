from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP773' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, evidence = map(Path, sys.argv[1:3])
wanted = defaultdict(set)
sample=json.loads(evidence.read_text())
def add(d,i,a,z,label,prior=('outside',)):
    assert a<z
    wanted[d,i,None].add((a,z,'profile3d.'+label,774,prior))

d,i='d0d61cde',10
F=sample['archive']
a,_=F['sketchHeader']
add(d,i,a,a+2,'pointCount')
for p,xyz,z,n in F['points']:
    assert p+10<xyz<z
    add(d,i,p+6,p+10,'pointNumber')
    add(d,i,xyz,xyz+24,'storedXYZ')
a,_=F['linesHeader']
add(d,i,a,a+2,'lineCount')
for p,a,P,s,u,v in F['lines']:
    add(d,i,p,p+4,'linePNumber')
    add(d,i,p+4,p+8,'lineSecondaryNumber')
    add(d,i,a,a+4,'lineEndpointSlots')
a,first,short=F['chainArray']
add(d,i,a,a+2,'railChainCount')
for p,z,P,ordinal,slots,tag in F['chains']:
    add(d,i,p,p+2,'railMemberCount')
    add(d,i,p+2,p+6,'railMemberPNumber')
    add(d,i,p+8,p+12,'railOrdinal')
    add(d,i,p+40,p+42,'railHandleCount')
    add(d,i,p+44,p+46,'railEndpointSlot')
    add(d,i,p+56,p+58,'railEndpointSlot')

prior = json.loads((BASE / 'EXP773' / 'counts.json').read_text())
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
