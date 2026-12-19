"""Verify the compact footers and their appearance-field correction in the atlas."""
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
    wanted={(h[:8],i,j):[(a,z,k,1286,(old,))for a,z,k,old in rows]
            for h,i,j,rows in data['rows']}
    stages=[{(h,i,j):r for h,i,j,r in checked(n,'delta') if (h,i,j) in wanted}
            for n in ATLAS_DELTAS if n!=1286]
    adds=Counter()
    refined=Counter()
    refined_unknown=0
    conflict=defaultdict(Counter)
    res=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(k,_,parts) in enumerate(streams):
            if k not in ('DisplayLists__Zip','DisplayLists__ZLB'):
                continue
            for j,p in enumerate(parts):
                key=h[:8],i,j
                field=wanted.pop(key,None)
                if not field:
                    continue
                current=p[-1]
                for stage in stages:
                    if patch:=stage.pop(key,None):
                        current=merge(current,patch,p[4])
                patch=plan(current,field,conflict)
                for a,z,label,_,prior in patch:
                    if prior=='outside':
                        adds[label]+=z-a
                    else:
                        refined[label]+=z-a
                        refined_unknown+=(z-a)*(labelled_unknown(label)-labelled_unknown(prior))
                res.append([*key,patch])
    assert not wanted and not any(stages) and not conflict
    assert adds==data['byLabel'] and refined==data['refined']
    n=sum(adds.values())
    unknown=sum(v for k,v in adds.items() if labelled_unknown(k))
    status=json.loads((BASE/'EXP1285/counts.json').read_text())
    status['remainingBytes']['expanded']-=n
    status['expandedExplicitUnknown']+=unknown+refined_unknown
    status['remainingExpandedDisplayLists']-=n
    status.update(byLabel=adds,newExpandedBytes=n,expandedExplicitUnknownChange=unknown+refined_unknown,
                  refinedExpandedBytes=sum(refined.values()),refinedByLabel=refined,
                  affectedSections=len(res),deltaSHA256=write(dest,sorted(res)))
    print(json.dumps(status,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
