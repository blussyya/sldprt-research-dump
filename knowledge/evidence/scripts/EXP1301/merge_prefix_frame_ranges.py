"""Apply only the measured prefixes and independently checked translations."""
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
    wanted={(h[:8],i,None):[(a,z,k,1301,tuple(t)) for a,z,k,t in rows]
            for h,i,rows in data['rows']}
    stages=[{(h,i,j):r for h,i,j,r in checked(n,'delta') if (h,i,j) in wanted}
            for n in ATLAS_DELTAS if n!=1301]
    ledger={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    added,refined=Counter(),Counter()
    preserved=defaultdict(Counter)
    res=[]
    for h,(c,_,_,_,streams) in read(186,'atlas').items():
        for i,(k,n,_) in enumerate(streams):
            key=h[:8],i,None
            ranges=wanted.pop(key,None)
            if not ranges:
                continue
            assert k=='Config-N-ResolvedFeatures'
            current=ledger.pop((h[:8],i))
            for stage in stages:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,n)
            patch=plan(current,ranges,preserved)
            for a,z,lab,_,prior in patch:
                if prior=='outside':
                    added[lab]+=z-a
                else:
                    assert prior=='displayPrefix.followingTripleUnknown'
                    assert lab=='displayPrefix.archivedLocalTranslation'
                    refined[lab]+=z-a
            if patch:
                res.append([*key,patch])
    assert not wanted and not ledger and not any(stages)
    saved=sum(preserved.values(),Counter())
    n=sum(added.values())
    reclassified=sum(refined.values())
    assert n+reclassified+sum(saved.values())==sum(data['counts'].values())
    unknown=sum(v for k,v in added.items() if labelled_unknown(k))-reclassified
    st=json.loads((BASE/'EXP1298/counts.json').read_text())
    st['remainingBytes']['extracted']-=n
    st['remainingResolvedFeatures']-=n
    st['extractedExplicitUnknown']+=unknown
    st.update(byLabel=added,proposedExtractedBytes=sum(data['counts'].values()),newExtractedBytes=n,
              refinedByLabel=refined,refinedExtractedBytes=reclassified,
              preservedBytes=sum(saved.values()),preservedByPriorLabel=saved,
              extractedExplicitUnknownChange=unknown,affectedStreams=len(res),
              deltaSHA256=write(dest,sorted(res)))
    print(json.dumps(st,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
