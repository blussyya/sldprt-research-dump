"""EXP-956. Place checked linear-pattern prefixes and copy indices."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP950' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
prefixes, groups = (json.loads(x.read_text()) for x in sources)

def mark(d,i,a,z,label,*earlier_labels):
    assert a<z
    wanted[d[:8],i,None].add((a,z,'linearPatternSurfaceId.'+label,956,('outside',*earlier_labels)))

def refs(d,i,a,role):
    mark(d,i,a,a+2,role+'ClassReference','copiedNamingLink.shortTag')
    mark(d,i,a+2,a+4,role+'DocumentWord','copiedNamingLink.owningConfigDocumentRef','copiedNamingLink.documentSlot')
    mark(d,i,a+4,a+8,role+'FeatureId','copiedNamingLink.featureId')
    mark(d,i,a+8,a+12,role+'SavedSecond','copiedNamingLink.savedSecond')

for q in prefixes:
    d,i,a=q['file'],q['stream'],q['position']
    assert q['zero'] and q['sharedClass'] and q['ownerInNamedTree'] and q['seedInNamedTree']
    mark(d,i,a-27,a-25,'literalMarker','sketch.object')
    mark(d,i,a-25,a-23,'literalSchema','sketch.object')
    mark(d,i,a-23,a-21,'literalNameLength','sketch.object')
    mark(d,i,a-21,a,'literalClass','sketch.object')
    mark(d,i,a,a+2,'zeroHeaderWordUnknown','sketch.object')
    refs(d,i,a+2,'owner')
    refs(d,i,a+18,'seed')

for q in groups:
    d,i,at=q['file'],q['stream'],q['indexAt']
    assert q['code']==18000 and at==40
    for r in q['rows']:
        a=r['offset']
        refs(d,i,a,'owner')
        refs(d,i,a+16,'seed')
        mark(d,i,a+at,a+at+4,'firstCopyIndexLE32')
        mark(d,i,a+at+4,a+at+8,'secondCopyIndexLE32')
        if r['withSeedWords']:
            mark(d,i,a+28,a+32,'nestedSeedIndexLE32')
            mark(d,i,a+32,a+36,'nestedSeedWordLE32')

prior = json.loads((BASE / 'EXP950' / 'counts.json').read_text())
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
                      remainingResolvedFeatures=prior['remainingResolvedFeatures']-sum(rf_added.values()),
                      **{k: prior[k] for k in keys}), indent=2, sort_keys=True))
