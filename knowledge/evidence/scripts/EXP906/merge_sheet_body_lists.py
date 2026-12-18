"""EXP-906. Assign the counted sheet-body table fields to the atlas."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP904' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
witness, = sources
for r in json.loads(witness.read_text())['lists']:
    d, i = r['file'][:8], r['stream']
    prior = ('outside','sheetMetal.object','sheetMetal.sectionUnknown','featureArchive.unknown')
    def add(a,z,label):
        wanted[d, i, None].add((a,z,'sheetBodyTable.'+label,906,prior))
    a=r['classOffset']
    e=r['firstClassEnd']
    c=r['childClass']
    add(a-8,a-4,'entryCount')
    add(a-4,a,'firstAtomCopy')
    add(a,e,'entryClassDeclaration')
    add(e,e+2,'parentCount')
    add(e+2,e+6,'atom')
    add(e+6,c,'modifierFeatureId')
    add(c,r['rows'][0]['feature'],'templateClassDeclaration')
    for x in r['rows'][1:]:
        a=x['header']
        q=x['feature']
        add(a,a+2,'entryClassRef')
        add(a+2,a+4,'parentCount')
        for k, _ in enumerate(x['parents']):
            add(a+4+4*k,a+8+4*k,'parentAtom')
        add(q-10,q-6,'atom')
        add(q-6,q-2,'modifierFeatureId')
        add(q-2,q,'templateClassRef')
prior = json.loads((BASE / 'EXP904' / 'counts.json').read_text())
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
