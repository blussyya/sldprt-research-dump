"""Place checked plane points and normals before the legacy contour matrix."""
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
        A=row['anchor']
        assert row['pose']==A+184
        assert row['onPlane'] and (row['normal'] or row['opposite']) and not any(row['shiftControl'])
        assert row['fixed']
        ranges=((56,80,'planePointMetres'),(80,104,'planeUnitNormal'),
                (104,129,'constantZerosUnknown'),(129,137,'constantOneF64Unknown'),
                (137,168,'nextConstantZerosUnknown'),(168,169,'constantOneU8Unknown'),
                (169,184,'lastConstantZerosUnknown'))
        wanted[row['file'][:8],row['stream'],None].extend(
            (A+a,A+z,'legacyContourFrame.'+k,1305,('outside',)) for a,z,k in ranges)
    stages=[{(h,i,j):r for h,i,j,r in checked(n,'delta') if (h,i,j) in wanted}
            for n in ATLAS_DELTAS if n!=1305]
    base={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    adds=Counter()
    preserved=defaultdict(Counter)
    res=[]
    for h,(c,_,_,_,streams) in read(186,'atlas').items():
        for i,(k,n,_) in enumerate(streams):
            key=h[:8],i,None
            R=wanted.pop(key,None)
            if not R:
                continue
            assert k=='Config-N-ResolvedFeatures' and c in (9000,10000,11000)
            cur=base.pop((h[:8],i))
            for stage in stages:
                if patch:=stage.pop(key,None):
                    cur=merge(cur,patch,n)
            patch=plan(cur,R,preserved)
            for a,z,lab,_,prior in patch:
                assert prior=='outside'
                adds[lab]+=z-a
            if patch:
                res.append([*key,patch])
    assert not wanted and not base and not any(stages)
    saved=sum(preserved.values(),Counter())
    n=sum(adds.values())
    u=sum(v for k,v in adds.items() if labelled_unknown(k))
    total=len(data['rows'])*128
    assert n+sum(saved.values())==total
    st=json.loads((BASE/'EXP1304/counts.json').read_text())
    st['remainingBytes']['extracted']-=n
    st['remainingResolvedFeatures']-=n
    st['extractedExplicitUnknown']+=u
    st.update(byLabel=adds,proposedExtractedBytes=total,newExtractedBytes=n,
              preservedBytes=sum(saved.values()),preservedByPriorLabel=saved,
              extractedExplicitUnknownChange=u,affectedStreams=len(res),deltaSHA256=write(dest,sorted(res)))
    print(json.dumps(st,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
