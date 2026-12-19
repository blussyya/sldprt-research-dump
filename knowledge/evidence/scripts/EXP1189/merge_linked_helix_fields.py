"""Map the independently read helix scalars and typed copies."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1188'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    wanted=defaultdict(set)
    for r in json.loads(proof.read_text()):
        if r['code']!=18000:
            continue
        assert r['arithmeticMatches']==1
        t=r['arc']
        rows=[(r['angleAt'],'startAngle'),(t,'height'),(t+8,'pitch'),(t+16,'turnCount')]
        rows.extend((a,'typedCopy'+k)for k,a in r['typedCopies'])
        wanted[r['file'][:8],r['stream'],None].update((a,a+8,'linkedHelix.'+k,1189,('outside',))for a,k in rows)
    assert len(wanted)==1
    ledger={(d,i):v for d,i,v in read(186,'ledger')if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if (d,i,j)in wanted}for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1188'/'counts.json').read_text())
    adds=Counter();result=[];conflicts=defaultdict(Counter)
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
                assert old=='outside' and not atlas.labelled_unknown(k)
                adds[k]+=z-a
    assert not wanted and not ledger and not any(prior)
    n=sum(adds.values())
    assert n==40
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingResolvedFeatures']-=n
    print(json.dumps(totals,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
