"""Place checked display suffix words and exact earlier scalar copies."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1189'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    W=defaultdict(set)
    data=json.loads(lzma.decompress(proof.read_bytes()))
    assert data['counts']['unshiftedScalarCopyAt63']==data['counts']['unshiftedScalarSource']==28
    for h,i,code,a,z,n,tail,value,accepted,offsets,copies,*_ in data['rows']:
        key=h,i,None
        rows=[]
        if accepted:
            assert offsets==[0] and value in (0,1)
            rows.extend(((z-17,z-9,'unitF64Unknown'),(z-9,z-6,'zeroPrefixUnknown'),
                         (z-6,z-4,'duplicatedU16Unknown'),(z-4,z,'duplicatedU32Unknown')))
        if 63 in copies:
            rows.extend(((a,a+8,'namedScalarF64'),(a+63,a+71,'copiedScalarF64')))
        if rows:
            W[key].update((a,z,'checkedDimensionDisplayPrefix.'+name,1190,('outside',))for a,z,name in rows)
    ledger={(d,i):v for d,i,v in read(186,'ledger')if (d,i,None)in W}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if (d,i,j)in W}for n in atlas.ATLAS_DELTAS]
    counts=json.loads((BASE/'EXP1189'/'counts.json').read_text())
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
    assert n==5310 and unknown==4862
    counts.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
