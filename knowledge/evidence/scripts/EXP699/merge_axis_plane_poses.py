"""EXP-699. Mark both checked poses of plane-intersection axes."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,682)]
from extend import checked, merge, plan, read, write
from importlib.util import module_from_spec, spec_from_file_location
spec = spec_from_file_location('previous_atlas', BASE/'EXP697'/'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
ATLAS_DELTAS, labelled_unknown = atlas.ATLAS_DELTAS, atlas.labelled_unknown


def main():
    out,source=map(Path,sys.argv[1:])
    wanted=defaultdict(set)
    for d,i,c,a,stop,first,second,word,one,link,two in json.loads(source.read_text())['rows']:
        assert second!=first and two[-2]<=stop
        targets=wanted[d,i,None]
        for role,q in (('firstPlane',one),('secondPlane',two)):
            p,rotate,tail,end,flag=q
            assert rotate==p+49 and tail==rotate+72*flag and end==tail+57
            fields=[(p,p+24,'originMetres'),(p+24,p+48,'normal'),
                    (p+48,rotate,'rotationFlag'),(tail,tail+24,'negativeOriginInPlaneMetres'),
                    (tail+24,tail+32,'unitScaleUnknown'),(tail+32,tail+33,'tailFlagUnknown'),
                    (tail+33,end,'tailTripletUnknown')]
            if flag:
                fields.append((rotate,tail,'rotationMatrix'))
            for u,v,kind in fields:
                targets.add((u,v,'axisConstruction.'+role+'.'+kind,698,('outside',)))
        p,k,comp,f,end,literal=link
        assert p==one[-2] and end==f+8 and not literal
        for u,v,kind in ((p,k,'shortClassTag'),(k,k+2,'nestedComponentClassTag'),
                (k+2,comp,'unitComponentClassTag'),(comp,comp+2,'componentMarker'),
                (comp+2,f,'componentFieldsUnknown'),(f,f+4,'featureId'),(f+4,end,'savedSecondUnknown')):
            targets.add((u,v,'axisConstruction.secondReference.'+kind,698,('outside',)))
    prior = json.loads((BASE/'EXP697'/'counts.json').read_text())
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
