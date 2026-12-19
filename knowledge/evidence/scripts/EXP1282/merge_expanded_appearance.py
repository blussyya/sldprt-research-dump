"""Verify the expanded appearance ranges against the prior atlas."""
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
    wanted={(h[:8],i,j):[(a,z,k,1282,('outside',))for a,z,k in ranges]
            for h,i,j,ranges in data['rows']}
    stages=[{(h,i,j):q for h,i,j,q in checked(n,'delta') if (h,i,j)in wanted}
            for n in ATLAS_DELTAS if n!=1282]
    C=Counter()
    residual=Counter()
    conflict=defaultdict(Counter)
    res=[]
    for h,(c,_,_,_,streams) in read(186,'atlas').items():
        for i,(k,_,parts) in enumerate(streams):
            if k not in ('DisplayLists__Zip','DisplayLists__ZLB'):
                continue
            for j,p in enumerate(parts):
                current=p[-1]
                key=h[:8],i,j
                for stage in stages:
                    if patch:=stage.pop(key,None):
                        current=merge(current,patch,p[4])
                if q:=wanted.pop(key,None):
                    patch=plan(current,q,conflict)
                    for a,z,label,_,prior in patch:
                        assert prior=='outside'
                        C[label]+=z-a
                    current=merge(current,patch,p[4])
                    res.append([*key,patch])
                residual[k]+=sum(z-a for a,z,label,*_ in current if label=='outside')
    assert not wanted and not any(stages) and not conflict
    assert C==data['labels']
    assert sum(C.values())==data['gaps']['located']
    status=json.loads((BASE/'EXP1281/counts.json').read_text())
    for drop in ('affectedStreams','byLabel','conflicts','deltaSHA256','explicitUnknownChange',
                 'newExtractedBytes','proposedExtractedBytes','refinedByLabel','refinedExtractedBytes'):
        status.pop(drop,None)
    n=sum(C.values())
    unknown=sum(v for k,v in C.items()if labelled_unknown(k))
    status['remainingBytes']['expanded']-=n
    status['expandedExplicitUnknown']+=unknown
    status['remainingExpandedDisplayLists']=5748-n
    status.update(newExpandedBytes=n,expandedExplicitUnknownChange=unknown,
                  byLabel=C,gaps=data['gaps'],affectedSections=len(res),
                  deltaSHA256=write(dest,sorted(res)))
    print(json.dumps(status,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
