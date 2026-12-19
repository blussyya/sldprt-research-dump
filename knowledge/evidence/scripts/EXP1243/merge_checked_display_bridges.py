"""Check the three checked display-bridge annotations against preceding atlas layers."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def main(favourite, modern, topology, dest):
    wanted=defaultdict(list)
    expected=Counter()
    for path in (favourite,modern,topology):
        report=json.loads(lzma.decompress(path.read_bytes()))
        expected.update(report['counts'])
        for h,i,rows in report['rows']:
            wanted[h,i,None].extend((a,z,label,1243,('outside',)) for a,z,label in rows)
    for rows in wanted.values():
        rows.sort()
        assert all(a[1]<=b[0] for a,b in zip(rows,rows[1:]))
    base={(h,i): rows for h,i,rows in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j): rows for h,i,j,rows in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1243]
    counts=json.loads((BASE/'EXP1241'/'counts.json').read_text())
    adds,kept=Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            q=wanted.pop(key,None)
            if not q:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            current=base.pop((h,i))
            for stage in prior:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,size)
            patch=plan(current,sorted(q),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,new,_,old in patch:
                assert old=='outside'
                adds[new]+=z-a
    assert not wanted and not base and not any(prior) and not kept
    assert adds==expected
    new=sum(adds.values())
    unknown=sum(n for k,n in adds.items() if labelled_unknown(k))
    counts.update(newExtractedBytes=new,refinedExtractedBytes=0,explicitUnknownChange=unknown,
                  byLabel=adds,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingResolvedFeatures']-=new
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
