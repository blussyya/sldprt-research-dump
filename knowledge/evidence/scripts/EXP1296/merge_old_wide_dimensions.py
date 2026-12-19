"""Verify the old dimension frames and preserve each earlier atlas label."""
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
    wanted={(h[:8],i,None):[(a,z,k,1296,('outside',))for a,z,k in rows]
            for h,i,rows in data['proposals']}
    stages=[{(h,i,j):r for h,i,j,r in checked(n,'delta') if(h,i,j)in wanted}
            for n in ATLAS_DELTAS if n!=1296]
    ledger={(h,i):r for h,i,r in read(186,'ledger')if(h,i,None)in wanted}
    adds=Counter()
    preserved=defaultdict(Counter)
    res=[]
    for h,(c,_,_,_,streams) in read(186,'atlas').items():
        for i,(k,n,_) in enumerate(streams):
            key=h[:8],i,None
            ranges=wanted.pop(key,None)
            if not ranges:
                continue
            assert k=='Config-N-ResolvedFeatures' and c in (7000,8000,9000)
            current=ledger.pop((h[:8],i))
            for stage in stages:
                if r:=stage.pop(key,None):
                    current=merge(current,r,n)
            patch=plan(current,ranges,preserved)
            for a,z,lab,_,prior in patch:
                assert prior=='outside'
                adds[lab]+=z-a
            res.append([*key,patch])
    assert not wanted and not ledger and not any(stages)
    saved=sum(preserved.values(),Counter())
    gross=sum(data['byLabel'].values())
    n=sum(adds.values())
    m=sum(saved.values())
    assert n+m==gross and m==968
    unknown=sum(v for k,v in adds.items()if labelled_unknown(k))
    st=json.loads((BASE/'EXP1293/counts.json').read_text())
    st['remainingBytes']['extracted']-=n
    st['remainingResolvedFeatures']-=n
    st['extractedExplicitUnknown']+=unknown
    st.update(byLabel=adds,proposedExtractedBytes=gross,newExtractedBytes=n,preservedBytes=m,
              preservedByPriorLabel=saved,extractedExplicitUnknownChange=unknown,
              affectedStreams=len(res),deltaSHA256=write(dest,sorted(res)))
    print(json.dumps(st,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
