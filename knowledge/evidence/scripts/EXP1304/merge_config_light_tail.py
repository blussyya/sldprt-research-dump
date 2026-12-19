"""Place the independently anchored code-15000 light tail ranges."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def main(proof,dest):
    data=json.loads(lzma.decompress(proof.read_bytes()))
    wanted=defaultdict(list)
    for row in data['rows']:
        h,i=row['file'],row['stream']
        wanted[h[:8],i,None].extend((a,z,k,1304,('outside',)) for a,z,k in row['fields'])
    stages=[{(h,i,j):r for h,i,j,r in checked(n,'delta') if (h,i,j) in wanted}
            for n in ATLAS_DELTAS if n!=1304]
    base={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    adds=Counter()
    conflict=defaultdict(Counter)
    res=[]
    for h,(c,_,_,_,streams) in read(186,'atlas').items():
        for i,(k,n,_) in enumerate(streams):
            key=h[:8],i,None
            R=wanted.pop(key,None)
            if not R:
                continue
            assert k=='Config-N' and c==15000
            cur=base.pop((h[:8],i))
            for stage in stages:
                if patch:=stage.pop(key,None):
                    cur=merge(cur,patch,n)
            patch=plan(cur,R,conflict)
            for a,z,lab,_,prior in patch:
                assert prior=='outside'
                adds[lab]+=z-a
            res.append([*key,patch])
    assert not wanted and not base and not any(stages) and not conflict
    n=sum(adds.values())
    u=sum(v for k,v in adds.items() if labelled_unknown(k))
    assert (n,u)==(data['counts']['newlyLocated'],data['counts']['explicitUnknown'])==(20602,9232)
    st=json.loads((BASE/'EXP1301/counts.json').read_text())
    st['remainingBytes']['extracted']-=n
    st['remainingConfigN']-=n
    st['extractedExplicitUnknown']+=u
    st.update(byLabel=adds,proposedExtractedBytes=n,newExtractedBytes=n,refinedByLabel={},
              refinedExtractedBytes=0,preservedBytes=0,preservedByPriorLabel={},
              extractedExplicitUnknownChange=u,affectedStreams=len(res),deltaSHA256=write(dest,sorted(res)))
    print(json.dumps(st,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
