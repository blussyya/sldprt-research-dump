"""Place the checked rotation arrays and the three unresolved following words."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1190'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    data=json.loads(lzma.decompress(proof.read_bytes()))
    assert data['counts']['orthogonal']==221 and data['counts']['shiftedMatrix']==0
    wanted=defaultdict(set)
    for h,i,code,a,z,n,p,err,det,oblique,norm,*_ in data['rows']:
        assert a+8<=p==z-113 and math_finite(norm) and det>0 and err<=1e-12
        wanted[h,i,None].update(((p,z-41,'displayPrefix.matrix3x3',1191,('outside',)),
                                 (z-41,z-17,'displayPrefix.followingTripleUnknown',1191,('outside',))))
    ledger={(d,i):v for d,i,v in read(186,'ledger')if (d,i,None)in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if (d,i,j)in wanted}for n in atlas.ATLAS_DELTAS]
    counts=json.loads((BASE/'EXP1190'/'counts.json').read_text())
    adds=Counter();conflicts=defaultdict(Counter);result=[];unknown=0
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,length,_)in enumerate(streams):
            d=h[:8];key=d,i,None;terms=wanted.pop(key,None)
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
    assert not wanted and not ledger and not any(prior)
    n=sum(adds.values())
    assert n==21216 and unknown==5304
    counts.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=1,sort_keys=True))


def math_finite(n):
    return n is not None and 0 <= n < float('inf')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
