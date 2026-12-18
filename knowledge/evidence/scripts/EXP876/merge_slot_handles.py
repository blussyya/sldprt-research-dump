"""EXP-876. Assign the six checked sketch slot handles and their framing."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP875' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
samples=[json.loads(lzma.decompress(p.read_bytes()) if p.suffix == ".xz" else p.read_bytes()) for p in sources]
for sample in samples:
    repeated=[r for r in sample['rows'] if r['file'].startswith('e8c40c25')]
    assert [(r['start'],r['precedingWord'])for r in repeated]==[(145332+158*i,i+1)for i in range(14)]
    for r in sample['rows']:
        if not r.get('match'):
            continue
        d,i,a=r['file'][:8],r['stream'],r['start']
        def mark(a,z,label):
            wanted[d,i,None].add((a,z,'slotSketch.'+label,876,('outside',)))
        if r['literalSlotClass']:
            mark(a-22,a-8,'classDeclaration')
        if d=='e8c40c25':
            mark(a-4,a,'savedSequenceWord')
        mark(a,a+17,'bodyMarker')
        mark(a+17,a+72,'prefixUnknown')
        for j,role in enumerate(('centreLine','midpoint','sideALine','sideBLine','firstCapArc','secondCapArc')):
            q=a+72+j*12
            mark(q,q+2,'handleClass')
            mark(q+2,q+4,role+'Slot')
            mark(q+4,q+8,'handleSentinel')
            mark(q+8,q+12,'handleTailUnknown')
        assert r['geomEnd']==a+144

prior = json.loads((BASE / 'EXP875' / 'counts.json').read_text())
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
