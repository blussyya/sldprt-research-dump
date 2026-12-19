"""Place the bounded forward-reference blocks and their checked IDs."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1194'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    data=json.loads(proof.read_text())
    assert data['counts']['closedBlock']==data['counts']['futureTarget']==100
    wanted=defaultdict(set)
    for h,i,c,a,slot,parent,sketch,target,kind,delta,config,shifted in data['rows']:
        assert c==9000 and delta>0 and (not shifted or config==0)
        marks=[(0,4,'slotUnknown'),(4,78,'zeroPrefixUnknown'),(78,82,'targetFeatureId'),
               (82,86,'referenceWordUnknown'),(86,90,'configurationId'),
               (90,94,'zeroBeforeSentinelsUnknown'),(94,102,'sentinelsUnknown'),
               (102,106,'zeroAfterSentinelsUnknown'),(106,110,'saveCode'),
               (110,122,'zeroTrailerUnknown'),(122,126,'shortWordsUnknown')]
        wanted[h,i,None].update((a+y,a+z,'configurationScopedForwardRef.'+name,1195,('outside',))for y,z,name in marks)
    ledger={(d,i):v for d,i,v in read(186,'ledger')if (d,i,None)in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if (d,i,j)in wanted}for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1194'/'counts.json').read_text())
    adds=Counter();conflicts=defaultdict(Counter);result=[];unknown=0
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,length,_)in enumerate(streams):
            d=h[:8];key=d,i,None;terms=wanted.pop(key,None)
            if not terms:continue
            assert kind=='Config-N-ResolvedFeatures'
            cur=ledger.pop((d,i))
            for layer in prior:
                if patch:=layer.pop(key,None):cur=merge(cur,patch,length)
            out=plan(cur,terms,conflicts)
            if out:result.append([*key,out])
            for a,z,k,_,old in out:
                assert old=='outside'
                adds[k]+=z-a
                unknown+=(z-a)*atlas.labelled_unknown(k)
    assert not wanted and not ledger and not any(prior)
    n=sum(adds.values())
    assert n==12600 and unknown==11400
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingResolvedFeatures']-=n
    totals['extractedExplicitUnknown']+=unknown
    print(json.dumps(totals,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
