"""Place the typed parallel dimension fields without replacing earlier readings."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous', BASE/'EXP1197'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    data=json.loads(proof.read_text())
    assert data['rows'] and data['counts'].get('wrongHandleWidth',0)==0
    wanted=defaultdict(set)
    for h,i,c,a,k,z,o,mode,owner,group,t,handle,labels,exact,close,form,npos in data['rows']:
        assert a<k<npos<z<o and mode in (1,2)
        assert o-z==(14 if c<6000 else 18 if c<10000 else 22)
        ranges=[(a,k,'parallelLength.dimensionDeclaration'),(k,k+4,'parallelLength.modeUnknown')]
        if form=='literal':
            ranges.append((k+4,npos,'parallelLength.parameterDeclaration'))
        else:
            assert npos==k+6
            ranges.append((k+4,npos,'parallelLength.parameterClassTag'))
        ranges.extend(((npos,npos+2,'parallelLength.nameNodeClassTag'),
                       (npos+2,z,'parallelLength.parameterCString'),
                       (z,o,'parallelLength.prefixUnknown'),
                       (o,o+8,'parallelLength.scalarMetres')))
        if handle:
            u,v,width=handle
            assert u<v<=a and a-v==width
            ranges.extend(((u,v,'parallelLength.handleDeclaration'),(v,a,'parallelLength.handleBodyUnknown')))
        wanted[h,i,None].update((p,q,label,1200,('outside',)) for p,q,label in ranges if p<q)
    ledger={(d,i):v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted} for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1197'/'counts.json').read_text())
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
            assert kind=='Config-N-ResolvedFeatures'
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
    assert adds['parallelLength.dimensionDeclaration']>0
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingResolvedFeatures']-=n
    totals['extractedExplicitUnknown']+=unknown
    print(json.dumps(totals, indent=2, sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
