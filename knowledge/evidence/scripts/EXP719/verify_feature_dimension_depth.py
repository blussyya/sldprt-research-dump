"""Check allocation indices and match D1 to the independently read far cap."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(p):
    return json.loads(Path(p).read_text())


def main(replay,stars,minus,plus,baseline):
    result=read(replay)
    caps={}
    for r in read(stars)['stars']:
        if len(r[-1])!=3:
            continue
        for face,ty,label,support,verts,origin in r[-1]:
            if label=='Y+':
                caps.setdefault((r[0],r[2]),set()).add(origin[1])
    counts=Counter()
    kinds=Counter()
    rows=[]
    for d,c,a,k,z,pre,post,index,kind,p,n,finite,value,isD1 in result['allocations']:
        counts['exactFourObjectSlots']+=post-pre==4 and [index,p,n]==[pre+1,pre+2,pre+3]
        counts['namedDepthD1']+=isD1
        counts['numericDepth']+=finite and value is not None
        choices=caps.get((d,c),set())
        counts['independentCap']+=len(choices)==1
        error=None
        if len(choices)==1 and finite:
            error=abs(value-next(iter(choices)))
            counts['matchesNativeCapAt1nm']+=error<=1e-9
            counts['matchesNativeCapBitwise']+=error==0
        kinds[c,k-a]+=1
        rows.append([d,c,a,k,z,pre,post,index,p,n,int(isD1),error])
    def wrapped(d):
        return sum(r[12]==0 for r in d['vertices'])
    counts['naturallyReadLaterWrappers']=wrapped(result)
    for label,file in (('minus',minus),('plus',plus),('baseline',baseline)):
        f=read(file)
        counts['controlAllocations.'+label]=len(f['allocations'])
        counts['controlLaterWrappers.'+label]=wrapped(f)
    return dict(counts=counts,forms=[[*k,n] for k,n in sorted(kinds.items())],
                archiveStops=result['counts'],rows=sorted(rows))


if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:]),sort_keys=True,indent=2))
