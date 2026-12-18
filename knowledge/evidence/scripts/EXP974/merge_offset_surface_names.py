"""EXP-974. Locate the checked offset-face name fields."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP970' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
source, = sources
values=json.loads(lzma.decompress(source.read_bytes()))

def mark(d,i,a,z,label):
    assert a<z
    wanted[d[:8],i,None].add((a,z,'offsetFaceName.'+label,974,('outside',)))

d, i = values['file'], values['stream']

for q in values['archive']:
    if not q.get('native'):
        continue
    a, o, s, z = (q['at'], q['ownerAt'], q['seedAt'], q['end'])
    for x, y, k in (
        (a,a+2,'wrapperShortTag'),(a+2,o,'wrapperContextUnknown'),
        (o,o+2,'ownerReferenceClass'),(o+2,o+4,'ownerDocumentWord'),
        (o+4,o+8,'ownerFeatureId'),(o+8,o+12,'ownerSavedSecond'),
        (s-4,s-2,'seedReferenceClass'),(s-2,s,'seedDocumentWord'),
        (s,s+4,'seedFeatureId'),(s+4,s+8,'seedSavedSecond'),(s+8,s+12,'seedKey')
    ):
        mark(d,i,x,y,k)
    if q['form']=='short':
        assert s==o+20
        mark(d,i,o+12,o+14,'seedShortTag')
        mark(d,i,o+14,o+16,'seedContextUnknown')
        if q['seedType']==83:
            mark(d,i,s+12,s+16,'seedMinusOne')
            mark(d,i,s+16,z,'seedTailUnknown')
        else:
            mark(d,i,s+12,z,'seedTailUnknown')
    else:
        assert q['form']=='literalFillet' and s+12==z
        mark(d,i,o+12,s-6,'seedLiteralDeclaration')
        mark(d,i,s-6,s-4,'seedContextUnknown')

prior = json.loads((BASE / 'EXP970' / 'counts.json').read_text())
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
