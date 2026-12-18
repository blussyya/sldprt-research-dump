"""EXP-970. Locate the checked surface-name fields."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP967' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
source, = sources
values=json.loads(lzma.decompress(source.read_bytes()))

def mark(d,i,a,z,label):
    assert a<z
    wanted[d[:8],i,None].add((a,z,'surfaceName.'+label,970,('outside',)))

def prefix(q, start, kind):
    d, i = q['file'], q['stream']
    for a, z, key in ((0, 2, 'referenceClass'), (2, 4, 'documentWord'),
                      (4, 8, 'featureId'), (8, 12, 'savedSecond')):
        mark(d, i, start+a, start+z, kind+key[0].upper()+key[1:])


for q in values:
    d, i, a, p = (q['file'], q['stream'], q['declaration'], q['body'])
    for lo, hi, key in ((a, a+2, 'literalMarker'), (a+2, a+4, 'literalSchema'),
                       (a+4, a+6, 'literalNameBytes'), (a+6, p, 'literalName')):
        mark(d, i, lo, hi, key)
    verified = q['read']['offsets'].get('0')
    if not verified:
        continue
    mark(d, i, p, p+2, 'outerWordUnknown')
    prefix(q, p+2, 'owner')
    if q['kind'] == 'moMirPatternSurfIdRep_c':
        mark(d, i, p+14, p+18, 'mirrorBetweenPrefixesUnknown')
        prefix(q, p+18, 'seed')
        continue
    if verified['keyStates']:
        mark(d, i, p+14, p+18, 'filletKey')
    for r in q['repeatKeys']:
        if not r['states']:
            continue
        a = r['at']
        mark(d, i, a, a+2, 'filletShortTag')
        mark(d, i, a+2, a+4, 'outerWordUnknown')
        prefix(q, a+4, 'owner')
        mark(d, i, a+16, a+20, 'filletKey')

prior = json.loads((BASE / 'EXP967' / 'counts.json').read_text())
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
