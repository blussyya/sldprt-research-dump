"""EXP-982. Locate the counted slot-region fields."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP979' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
source, = sources
values=json.loads(lzma.decompress(source.read_bytes()))

def mark(d,i,a,z,label):
    assert a<z
    wanted[d[:8],i,None].add((a,z,'slotRegion.'+label,982,('outside',)))

for q in values:
    d, i, a, z = q['file'], q['stream'], q['begin'], q['end']
    mark(d,i,a,a+2,'outerArrayTag')
    mark(d,i,a+2,a+4,'groupCount')
    p = a+4
    for g in q['groups']:
        a0 = g['at']
        assert p==a0
        mark(d,i,a0,a0+2,'groupClassTag')
        mark(d,i,a0+2,a0+4,'memberArrayTag')
        mark(d,i,a0+4,a0+6,'memberCount')
        p = a0+6
        for r in g['members']:
            s = r['at']
            assert s==p
            mark(d,i,s,s+2,r['kind']+'HandleTag')
            mark(d,i,s+2,s+4,r['kind']+'Slot'+('Unknown' if r['ends'] is None else ''))
            mark(d,i,s+4,s+8,'handleMinusOne')
            mark(d,i,s+8,s+12,'handleZero')
            p = s+12
        assert p==g['end']
    assert p+30==z
    mark(d,i,p,p+18,'footerZeroUnknown')
    mark(d,i,p+18,p+22,'followingSlotOrdinalCopy')
    mark(d,i,p+22,z,'footerWordsUnknown')

prior = json.loads((BASE / 'EXP979' / 'counts.json').read_text())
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
        assert kind=='Config-N-ResolvedFeatures'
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
                      remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,remainingCAMStream=prior['remainingCAMStream'],
                      **{k: prior[k] for k in keys}), indent=2, sort_keys=True))
