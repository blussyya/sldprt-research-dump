"""EXP-965. Locate the checked trim-reference fields."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP962' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
source, = sources
values=json.loads(lzma.decompress(source.read_bytes()))

def mark(d,i,a,z,label):
    assert a<z
    wanted[d[:8],i,None].add((a,z,'trimEdgeReference.'+label,965,('outside',)))

for q in values:
    d,i,a,p=q['file'],q['stream'],q['at'],q['body']
    r,=q['variants']
    f=r['fields']
    mark(d,i,a,a+2,'literalMarker')
    mark(d,i,a+2,a+4,'literalSchema')
    mark(d,i,a+4,a+6,'literalNameBytes')
    mark(d,i,a+6,p,'literalName')
    if r['mode']=='short':
        assert f==p+6
        mark(d,i,p,p+2,'outerWordUnknown')
        mark(d,i,p+2,p+4,'classReference')
        mark(d,i,p+4,p+6,'documentWord')
    else:
        a,n,_,gap,_=r['details']
        o=p+a;z=o+4+2*n
        assert z+gap==f
        mark(d,i,o-4,o,'configurationLeadSentinel')
        mark(d,i,o,o+4,'configurationCStringHeader')
        mark(d,i,o+4,z,'configurationCString')
        mark(d,i,z,f,'configurationGapUnknown')
    mark(d,i,f,f+4,'sketchFeatureId')
    mark(d,i,f+4,f+8,'savedReferenceSecond')
    mark(d,i,f+8,f+12,'localTrimIndex')
    mark(d,i,f+12,f+16,'zeroWord')

prior = json.loads((BASE / 'EXP962' / 'counts.json').read_text())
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
