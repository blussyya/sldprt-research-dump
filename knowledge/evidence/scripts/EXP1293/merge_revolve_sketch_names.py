"""Verify the Rotation-bound sketch-name ranges against the preceding ResolvedFeatures atlas."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def main(proposals,dest):
    data=json.loads(lzma.decompress(proposals.read_bytes()))
    wanted={(h[:8],i,None):[(a,z,k,1293,('outside',))for a,z,k in rows]
            for h,i,rows in data['proposals']}
    stages=[{(h,i,j):r for h,i,j,r in checked(n,'delta') if (h,i,j) in wanted}
            for n in ATLAS_DELTAS if n!=1293]
    ledger={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    adds=Counter()
    conflict=defaultdict(Counter)
    res=[]
    for h,(c,_,_,_,streams) in read(186,'atlas').items():
        for i,(k,n,_) in enumerate(streams):
            key=h[:8],i,None
            field=wanted.pop(key,None)
            if not field:
                continue
            assert c==9000 and k=='Config-N-ResolvedFeatures'
            current=ledger.pop((h[:8],i))
            for stage in stages:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,n)
            patch=plan(current,field,conflict)
            for a,z,label,_,prior in patch:
                assert prior=='outside'
                adds[label]+=z-a
            res.append([*key,patch])
    assert not wanted and not ledger and not any(stages) and not conflict
    assert adds==data['byLabel']
    n=sum(adds.values())
    unknown=sum(v for k,v in adds.items() if labelled_unknown(k))
    assert n==data['added'] and unknown==data['unknown']
    status=json.loads((BASE/'EXP1291/counts.json').read_text())
    status['remainingBytes']['extracted']-=n
    status['extractedExplicitUnknown']+=unknown
    status['remainingResolvedFeatures']-=n
    for k in ('newExpandedBytes','expandedExplicitUnknownChange','refinedExpandedBytes','refinedByLabel',
              'affectedSections','residualBySaveCode'):
        status.pop(k,None)
    status.update(byLabel=adds,newExtractedBytes=n,extractedExplicitUnknownChange=unknown,
                  rotationSketchNameGapBytesOutside=sum(z-a for _,_,rows in data['left'] for a,z in rows),
                  affectedStreams=len(res),deltaSHA256=write(dest,sorted(res)))
    print(json.dumps(status,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
