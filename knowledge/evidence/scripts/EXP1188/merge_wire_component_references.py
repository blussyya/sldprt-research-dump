"""Map the read fields of the two original helix references."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1187'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    wanted=defaultdict(set)
    for r in json.loads(proof.read_text())['rows']:
        if r.get('kind')!='shortThenReferenceCurve':
            continue
        assert r['literalTargetClass']==['moHelix_c'] and r['markers']==[3]
        assert r['idControls']==r['unitControls']==[0]
        z,q,u=r['childAt'],r['targetAt'],r['unitAt']
        # The class name has 22 ASCII bytes. Keep the short context words separate.
        spans=[(z,z+2,'wrapperTag'),(z+2,z+8,'literalDeclaration'),
               (z+8,z+30,'literalClassName'),(z+30,z+32,'componentTag'),
               (z+32,z+36,'componentSelectorUnknown'),
               (q,q+4,'featureId'),(q+32,q+44,'sentinelWords'),
               (q+44,q+48,'markerZero'),(q+48,q+52,'retainedReleaseWordUnknown'),
               (u,u+8,'unitValueUnknown')]
        wanted[r['file'],r['stream'],None].update((a,b,'wirePathComponent.'+k,1188,('outside',))for a,b,k in spans)
    assert len(wanted)==2
    ledger={(d,i):v for d,i,v in read(186,'ledger')if (d,i,None)in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j)in wanted}for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1187'/'counts.json').read_text())
    conflicts=defaultdict(Counter)
    result=[];adds=Counter();unknown=0
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,length,_)in enumerate(streams):
            d=h[:8]
            key=d,i,None
            terms=wanted.pop(key,None)
            if not terms:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            cur=ledger.pop((d,i))
            for level in prior:
                if patch:=level.pop(key,None):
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
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingResolvedFeatures']-=n
    totals['extractedExplicitUnknown']+=unknown
    print(json.dumps(totals,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
