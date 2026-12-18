"""EXP-872. Assign the recovered two-handle groups and trailers."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP871' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, *sources = map(Path, sys.argv[1:])
wanted = defaultdict(set)
samples=[json.loads(lzma.decompress(p.read_bytes()) if p.suffix == ".xz" else p.read_bytes()) for p in sources]
for sample in samples:
    for check in sample['rows']:
        d,i=check['file'][:8],check['stream']
        def mark(a,z,label):
            if a<z:
                wanted[d,i,None].add((a,z,'modernRelationVariant.'+label,872,('outside',)))
        a=check['group']
        mark(a,a+2,'twoHandleCount')
        for p,q,kind,dispatch,flag,H,extra,o,geometry,residual,wrong in check['checks']:
            assert len(H)==2 and o in (26,28,29)
            mark(p,p+o,'prefixUnknown')
            mark(p+o,p+o+4,'kind')
            mark(p+o+4,p+o+6,'dispatchWordUnknown')
            mark(p+o+6,p+o+8,'selector')
            h=p+o+(16 if o==26 else 14)
            mark(p+o+8,h,'beforeHandlesUnknown')
            for _ in H:
                mark(h,h+2,'handleTag');mark(h+2,h+4,'handleSlot')
                mark(h+4,h+8,'handleSentinel');mark(h+8,h+12,'handleTailUnknown')
                h+=12
            mark(h,q-extra,'footerUnknown')
            if extra:
                assert extra==4
                mark(q-extra,q,'extraSentinel')
        end=check['end']
        mark(end,end+2,'emptyThreeHandleCount')
        mark(end+2,end+12,'trailerUnknown')
        mark(end+12,end+14,'nextObjectTag')

prior = json.loads((BASE / 'EXP871' / 'counts.json').read_text())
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
