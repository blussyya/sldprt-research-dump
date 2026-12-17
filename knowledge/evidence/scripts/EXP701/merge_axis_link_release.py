"""EXP-701. Add verified axis link version fields."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,682)]
from extend import checked, merge, plan, read, write
from importlib.util import module_from_spec, spec_from_file_location
spec = spec_from_file_location('previous_atlas', BASE/'EXP699'/'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
ATLAS_DELTAS, labelled_unknown = atlas.ATLAS_DELTAS, atlas.labelled_unknown


def main():
    out,source=map(Path,sys.argv[1:])
    wanted=defaultdict(set)
    for d,i,code,axis,owner,created,changed,blocks in json.loads(source.read_text())['rows']:
        assert len(blocks)==2
        targets=wanted[d,i,None]
        for j,(start,stop,marker,end,version,save,clock) in enumerate(blocks):
            assert marker==start+30 and end-marker in (8,12) and version==end+4
            assert save==changed and version+4<=stop
            p='axisConstruction.link'+str(j+1)+'.'
            for u,v,kind in ((marker,end,'versionSentinels'),(end,version,'versionSpacerUnknown'),
                             (version,version+4,'featureLastChangeRelease')):
                targets.add((u,v,p+kind,700,('outside',)))
            if j==1 and clock:
                targets.add((start-4,start,'axisConstruction.secondReference.sourceSavedSecond',700,
                             ('axisConstruction.secondReference.savedSecondUnknown',)))
    prior = json.loads((BASE/'EXP699'/'counts.json').read_text())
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
