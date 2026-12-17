"""Map checked display tails with an independent archive tag witness."""
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,682)]
from extend import checked, merge, plan, read, write
from importlib.util import module_from_spec, spec_from_file_location
spec = spec_from_file_location('previous_atlas', BASE/'EXP706'/'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
ATLAS_DELTAS, labelled_unknown = atlas.ATLAS_DELTAS, atlas.labelled_unknown


def main():
    out,source=map(Path,sys.argv[1:])
    wanted=defaultdict(set)
    with lzma.open(source,'rt') as stream:
        rows=json.load(stream)['rows']
    for d,i,code,p,a,z,owner,q,end,t,x,strings,tag,copied,peer,seeds in rows:
        if not tag:
            continue
        assert a<=q<end<t<x<z and t-end in (282,310) and x-t==10
        assert x+max(strings)+4<=z
        fields=[(q,end,'fourCStrings'),
                (t,t+2,'favoriteShortTag'),(t+2,x,'favoriteSentinels'),
                (x+4,x+12,'settingF64Unknown'),
                (x+20,x+28,'duplicatedF64Unknown'),(x+36,x+44,'duplicateF64Unknown'),
                (x+70,x+142,'identityMatrix')]
        fields.extend((x+j,x+j+4,'emptyCString') for j in strings)
        for u,v,label in fields:
            wanted[d,i,None].add((u,v,'parameterDisplayTail.'+label,707,('outside',)))
    prior = json.loads((BASE/'EXP706'/'counts.json').read_text())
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
