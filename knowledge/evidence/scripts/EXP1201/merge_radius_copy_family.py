"""Place the checked fillet radius fields without replacing earlier readings."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous', BASE/'EXP1200'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    data=json.loads(proof.read_text())
    assert data['counts']['checked']==56
    wanted=defaultdict(set)
    for h,i,c,a,k,owner,kind,n,display,p,z,o,form,copies in data['rows']:
        assert a<k<=p<z<o and n==1
        first,second,third=copies
        assert second==first+234 and third==first+258
        d=k+(6+len('moDisplayRadialDim_c') if display=='literal' else 2 if display=='short' else 0)
        assert d<=p
        marks=[(a-4,a-2,'listTagUnknown'),(a-2,a,'entryCount'),
               (a,k,'radiusObjectDeclaration')]
        if d>k:
            marks.append((k,d,'displayDeclaration' if display=='literal' else 'displayTagUnknown'))
        marks.extend(((d,p,'displayIntervalUnknown'),(p,z,'typedRadiusDeclaration'),
                      (z,o,'namedParameterIntervalUnknown'),(o,o+8,'radiusMetres')))
        cursor=o+8
        for q in copies:
            if cursor<o+q:
                marks.append((cursor,o+q,'betweenCopiesUnknown'))
            marks.append((o+q,o+q+8,'copiedRadiusMetres'))
            cursor=o+q+8
        wanted[h,i,None].update((p,q,'radiusCopyFamily.'+label,1201,('outside',))
                                 for p,q,label in marks if p<q)
    ledger={(d,i):v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted} for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1200'/'counts.json').read_text())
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
    assert adds['radiusCopyFamily.radiusObjectDeclaration']>0
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingResolvedFeatures']-=n
    totals['extractedExplicitUnknown']+=unknown
    print(json.dumps(totals, indent=2, sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
