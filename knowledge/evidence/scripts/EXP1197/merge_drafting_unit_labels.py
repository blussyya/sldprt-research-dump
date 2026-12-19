"""Place the counted drafting unit labels and leave neighboring fields unknown."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous', BASE/'EXP1196'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    data=json.loads(proof.read_text())
    assert len(data['rows'])==224
    wanted=defaultdict(set)
    for h,i,c,a,p,e,z,n,forms,offsets,_ in data['rows']:
        assert 7000<=c<=19000 and n in (10,20)
        assert a<=p-12<p<e<=z
        assert len(forms)==len(offsets)==n
        assert offsets[0][0]==p and offsets[-1][1]==e
        assert all(x[1]==y[0] for x,y in zip(offsets,offsets[1:]))
        ranges=[(p-12,p-4,'draftingExclusionList.prefixWordsUnknown',1197,('outside',)),
                (p-4,p,'draftingExclusionList.stringCount',1197,('outside',))]
        ranges.extend((start,end,'draftingExclusionList.unitCString',1197,('outside',))
                      for start,end in offsets)
        wanted[h,i,None].update(ranges)
    ledger={(d,i):v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted} for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1196'/'counts.json').read_text())
    adds=Counter()
    conflicts=defaultdict(Counter)
    result=[]
    unknown=0
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,length,_) in enumerate(streams):
            d=h[:8]
            key=d,i,None
            terms=wanted.pop(key,None)
            if not terms:
                continue
            assert kind=='Config-N'
            cur=ledger.pop((d,i))
            for layer in prior:
                if patch:=layer.pop(key,None):
                    cur=merge(cur,patch,length)
            out=plan(cur,terms,conflicts)
            if out:
                result.append([*key,out])
            for a,z,k,_,old in out:
                assert old=='outside'
                adds[k]+=z-a
                unknown+=(z-a)*atlas.labelled_unknown(k)
    assert not wanted and not ledger and not any(prior)
    n=sum(adds.values())
    assert not conflicts and adds['draftingExclusionList.stringCount']==896
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingConfigN']-=n
    totals['extractedExplicitUnknown']+=unknown
    print(json.dumps(totals, indent=2, sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
