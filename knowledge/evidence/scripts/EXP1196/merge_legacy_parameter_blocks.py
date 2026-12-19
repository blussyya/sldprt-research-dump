"""Mark the checked parameter prefix and keep unassigned fields unknown."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous', BASE/'EXP1195'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output,proof):
    data=json.loads(proof.read_text())
    assert data['counts']['checked']==124 and data['counts']['lastMarker']==74
    wanted=defaultdict(set)
    for h,i,c,z,p,u,v,w,tail in data['rows']:
        assert tail==(11000<=c<=13000)
        assert p+(184 if tail else 128)<=z
        marks=[(-u,-u+8,'preOneF64Unknown'),(-v,-v+8,'negativeOneF64Unknown'),
               (-w,-w+12,'preMarkerUnknown'),(0,4,'emptyCString'),(4,28,'threeF64Unknown'),
               (62,70,'oneF64Unknown'),(120,128,'oneF64Unknown')]
        if tail:
            marks.append((176,184,'tailPairUnknown'))
        cursor=marks[0][0]
        ranges=[]
        for a,end,name in marks:
            if cursor<a:
                ranges.append((p+cursor,p+a,'parameterBlockLegacy.interveningUnknown',1196,('outside',)))
            ranges.append((p+a,p+end,'parameterBlockLegacy.'+name,1196,('outside',)))
            cursor=end
        wanted[h,i,None].update(ranges)
    ledger={(d,i):v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted} for n in atlas.ATLAS_DELTAS]
    totals=json.loads((BASE/'EXP1195'/'counts.json').read_text())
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
    assert not conflicts and adds['parameterBlockLegacy.emptyCString']==496
    totals.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(result),
                  conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    totals['remainingBytes']['extracted']-=n
    totals['remainingResolvedFeatures']-=n
    totals['extractedExplicitUnknown']+=unknown
    print(json.dumps(totals, indent=2, sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
