"""Add empty-handle circle fields with a checked sketch and arc."""
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,682)]
from extend import checked, merge, plan, read, write
from importlib.util import module_from_spec, spec_from_file_location
spec = spec_from_file_location('previous_atlas', BASE/'EXP701'/'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
ATLAS_DELTAS, labelled_unknown = atlas.ATLAS_DELTAS, atlas.labelled_unknown


def main():
    out,source=map(Path,sys.argv[1:])
    wanted=defaultdict(set)
    with lzma.open(source,'rt') as stream:
        rows=json.load(stream)['rows']
    for d,i,code,p,a,z,h,sketch,slot,count,owner,typ,flag,fit in rows:
        assert h-a==(44 if code>=18000 else 43) and z-a==111+(code>=18000)
        assert 0<=slot<count and typ in (3,15) and flag in (0,1)
        value=('diameterMetres' if typ==15 else 'radiusMetres') if flag==0 and fit else 'storedValueF64'
        slot_label='arcSlot' if fit else 'slotUnknown'
        fields=((a,a+8,value),(h-12,h-8,'dimensionType'),(h-8,h-6,'handleCount'),
                (h-6,h-4,'valueFlagUnknown'),(h,h+2,'firstClassTag'),(h+2,h+4,slot_label),
                (h+4,h+8,'firstHandleMinusOne'),(h+8,h+12,'firstZeroWordUnknown'),
                (h+12,h+14,'emptyClassTag'),(h+14,h+24,'emptyHandleMarker'),
                (h+24,h+26,'emptyTrailerUnknown'))
        for u,v,label in fields:
            wanted[d,i,None].add((u,v,'compactCircle.'+label,705,('outside',)))
    prior = json.loads((BASE/'EXP701'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS]
    changes,conflicts,added,refined = [],defaultdict(Counter),Counter(),Counter()
    explicit = 0
    for sha,(_,_,_,_,streams) in read(186,'atlas').items():
        d = sha[:8]
        for i,(kind,size,_) in enumerate(streams):
            key = (d,i,None)
            if not (proposals:=wanted.pop(key,())):
                continue
            assert kind=='Config-N-ResolvedFeatures'
            rows = ledger[d,i]
            for layout in deltas:
                if p:=layout.get(key):
                    rows = merge(rows,p,size)
            clip = plan(rows,proposals,conflicts)
            if clip:
                changes.append([*key,clip])
            for a,z,k,_,previous in clip:
                if previous=='outside':
                    added[k] += z-a
                else:
                    refined[k] += z-a
                explicit += (z-a)*(labelled_unknown(k)-labelled_unknown(previous))
    assert not wanted
    changes.sort(key=lambda r:r[:2])
    n = sum(added.values())
    remainder = Counter(prior['remainingBytes'])
    remainder['extracted'] -= n
    print(json.dumps(dict(deltaSHA256=write(out,changes), byLabel=added, conflicts=conflicts,
                          newExtractedBytes=n, refinedExtractedBytes=sum(refined.values()),
                          refinedByLabel=refined, remainingBytes=remainder,
                          extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
                          expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                          remainingDownstreamIdData=prior['remainingDownstreamIdData'],
                          remainingCMgr=prior['remainingCMgr'],
                          remainingVisualStates=prior['remainingVisualStates'],
                          remainingExpanded=prior['remainingExpanded'],
                          remainingDisplayLists=prior['remainingDisplayLists']),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
