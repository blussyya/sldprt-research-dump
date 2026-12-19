"""Place the checked end-spec fields and retain the unknown display interval."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous', BASE/'EXP1201'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof,native):
    data=json.loads(proof.read_text())
    assert data['counts']['accepted']==172
    accepted=set()
    for h,i,c,a,owner,child,mode,direction,form,pose,n,error in json.loads(native.read_text())['rows']:
        if mode==0 and n and error[0]<=1e-9 and error[1]>1e-9:
            accepted.add((h,i,a))
    assert len(accepted)==3
    wanted=defaultdict(set)
    for h,i,c,p,t,parallel,at,owner,group,kind,body,baseline in data['rows']:
        assert p<t<t+24<parallel<at and kind=='literalHead'
        side,flag,reverse,mode,companion,view=body
        direction_verified=(h,i,p) in accepted
        name='blindDirection' if direction_verified else 'directionWordUnknown'
        condition='endCondition' if mode in (0,6) else 'endConditionWordUnknown'
        marks=[(p,t,'declaration'),(t,t+10,'beforeDirectionUnknown'),(t+10,t+14,name),
               (t+14,t+16,'beforeModeUnknown'),(t+16,t+20,condition),
               (t+20,t+24,'companionModeUnknown')]
        a=t+24
        if view=='literal':
            z=a+6+len('moDisplayDistanceDim_c')
            assert z<parallel
            marks.append((a,z,'displayDimensionDeclaration'))
            a=z
        if a<parallel:
            marks.append((a,parallel,'beforeTypedLengthUnknown'))
        wanted[h,i,None].update((a,z,'joinedEndSpec.'+k,1202,('outside',)) for a,z,k in marks)
    ledger={(d,i):v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted} for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1201'/'counts.json').read_text())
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
    assert adds['joinedEndSpec.declaration']>0
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingResolvedFeatures']-=n
    totals['extractedExplicitUnknown']+=unknown
    print(json.dumps(totals, indent=2, sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
