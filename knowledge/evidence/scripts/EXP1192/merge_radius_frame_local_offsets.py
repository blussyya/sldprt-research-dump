"""Refine the offset triple only for the verified radius-frame circles."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1191'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write

LABEL='displayPrefix.radiusFrameLocalOffset'


def main(output,proof):
    data=json.loads(proof.read_text())
    W=defaultdict(set)
    for h,i,c,a,z,k,labels,stage,all_matches,column,row,options in data['rows']:
        if k!='radius' or not column:
            continue
        assert all_matches and labels and 0 in options
        W[h,i,None].add((z-41,z-17,LABEL,1192,('displayPrefix.followingTripleUnknown',)))
    ledger={(d,i):v for d,i,v in read(186,'ledger')if (d,i,None)in W}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if (d,i,j)in W}for n in atlas.ATLAS_DELTAS]
    counts=json.loads((BASE/'EXP1191'/'counts.json').read_text())
    refined=Counter();conflicts=defaultdict(Counter);result=[]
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
                assert atlas.labelled_unknown(old) and not atlas.labelled_unknown(k)
                refined[k]+=z-a
    assert not W and not ledger and not any(prior)
    n=sum(refined.values())
    assert n==360
    counts.update(newExtractedBytes=0,refinedExtractedBytes=n,byLabel={},refinedByLabel=refined,
                  byStream={'Config-N-ResolvedFeatures':0},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    counts['extractedExplicitUnknown']-=n
    print(json.dumps(counts,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
