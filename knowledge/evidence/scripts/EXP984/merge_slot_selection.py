"""EXP-984. Locate the checked slot selector fields."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP982' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
source, = sources
values=json.loads(lzma.decompress(source.read_bytes()))

def mark(d,i,a,z,label):
    assert a<z
    verified = {'groupIndex': ('sketchChain.ordinalWord',),
                'emptyCString': ('sketchChain.tailUnknown',),
                'minusOne': ('sketchChain.tailUnknown',)}
    wanted[d[:8],i,None].add((a,z,'slotSelection.'+label,984,('outside',)+verified.get(label,())))

for q in values:
    d, i, a, z = q['file'], q['stream'], q['at'], q['end']
    mark(d,i,a,a+8,'prefixWordsUnknown')
    mark(d,i,a+8,a+12,'selectorCount')
    p = a+12
    for r in q['rows']:
        a0, q0, end = r['at'], r['groupAt'], r['end']
        assert p==a0 and q0==a0+6+4*r['count']
        for u, v, field in (
            (a0,a0+2,'shortClassTag'),(a0+2,a0+4,'keyCount'),
            (a0+4,q0-2,'arcPNumber' if r['count']==1 else 'memberPermutation'),
            (q0-2,q0,'groupFlagUnknown'),(q0,q0+4,'groupIndex'),
            (q0+4,q0+8,'groupWordUnknown'),(q0+8,q0+12,'minusOne'),
            (q0+12,q0+20,'tailZeroUnknown'),(q0+20,q0+28,'tailRepeatedWordsUnknown'),
            (q0+28,q0+32,'emptyCString'),(q0+32,q0+34,'tailShortZeroUnknown'),
            (q0+34,q0+38,'minusOne'),(q0+38,end,'tailZeroUnknown')
        ):
            mark(d,i,u,v,field)
        p = end
    assert p==z

prior = json.loads((BASE / 'EXP982' / 'counts.json').read_text())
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
