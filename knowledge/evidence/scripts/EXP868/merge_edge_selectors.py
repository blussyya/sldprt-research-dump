"""EXP-868. Assign the checked body atoms and four-name edge selectors."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP866' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
samples=[json.loads(lzma.decompress(p.read_bytes()) if p.suffix == ".xz" else p.read_bytes()) for p in sources]
def add(d,i,a,z,label,prior=('outside',)):
    assert a<z
    wanted[d,i,None].add((a,z,'nestedEdgeSelector.'+label,868,prior))

for sampleset in samples:
    for s in sampleset:
        d,i=s['file'][:8],s['stream']
        records=[r for r in s['archiveRecords'] if 'names' in r]
        assert len(records)==len(s['records'])
        a=records[0]['offset']
        last=s['archiveRecords'][-1]
        end=last['offset']+last['length']
        add(d,i,a-4,a-2,'groupTag')
        add(d,i,a-2,a,'bodyRecordCount')
        add(d,i,end,end+2,'closingGroupTag')
        add(d,i,end+2,end+4,'emptyGroupCount')
        for r in records:
            t=r['offset']
            add(d,i,t+11,t+19,'bodyAtom',('outside','topologyComponent.bodyUnknown'))
            add(d,i,t+84,t+86,'nestedObjectTag')
            assert len(r['names'])==4
            for j,(p,*_) in enumerate(r['names']):
                add(d,i,p+8,p+20,'supportFaceName' if j<2 else 'endpointContextName')

prior = json.loads((BASE / 'EXP866' / 'counts.json').read_text())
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
