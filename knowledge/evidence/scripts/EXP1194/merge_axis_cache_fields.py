"""Map the checked part of the fixed trailing axis cache."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1193'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    data=json.loads(proof.read_text())
    assert data['counts']['checkedCache']==data['counts']['directionWithin1e12']==150
    W=defaultdict(set)
    for h,i,c,owner,next_owner,a,source,literal,error,span,angle,end,matches,axis in data['rows']:
        assert c==9000 and angle<=1e-12
        fields=[(80,88,'spanMetres'),(88,104,'unitWordsUnknown'),(104,128,'cachedStart'),
                (128,152,'unitDirection'),(152,160,'extraF64Unknown')]
        W[h,i,None].update((a+p,a+q,'trailingAxisCache.'+k,1194,('outside',))for p,q,k in fields)
    ledger={(d,i):v for d,i,v in read(186,'ledger')if (d,i,None)in W}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if (d,i,j)in W}for n in atlas.ATLAS_DELTAS]
    counts=json.loads((BASE/'EXP1193'/'counts.json').read_text())
    adds=Counter();conflicts=defaultdict(Counter);result=[];unknown=0
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,length,_)in enumerate(streams):
            d=h[:8];key=d,i,None;terms=W.pop(key,None)
            if not terms:continue
            assert kind=='Config-N-ResolvedFeatures'
            cur=ledger.pop((d,i))
            for delta in prior:
                if patch:=delta.pop(key,None):cur=merge(cur,patch,length)
            out=plan(cur,terms,conflicts)
            if out:result.append([*key,out])
            for a,z,k,_,old in out:
                assert old=='outside'
                adds[k]+=z-a
                unknown+=(z-a)*atlas.labelled_unknown(k)
    assert not W and not ledger and not any(prior)
    n=sum(adds.values())
    assert n==12000 and unknown==3600
    counts.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
