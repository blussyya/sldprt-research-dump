"""Map checked plane limits and the accompanying coplanar marker."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def request(proof):
    wanted=defaultdict(set)
    for r in json.loads(lzma.decompress(proof.read_bytes()))['rows']:
        if not r['exactLimits'] or r['planeResidual']>1e-9:
            continue
        a,b=r['point'],r['limits']
        assert r['left']<=a<a+24<b-1<b+32<=r['end'] and r['zeroSeparator']
        fields=((a,a+24,'partSpaceMarkerXYZ'),(b-1,b,'separatorUnknown'),(b,b+32,'savedPlaneLimits'))
        group=wanted[r['file'][:8],r['stream'],None]
        for lo,hi,name in fields:
            group.add((lo,hi,'indexedReferencePlaneBounds.'+name,1251,('outside',)))
    return wanted


def main(proof,dest):
    wanted=request(proof)
    base={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1251]
    counts=json.loads((BASE/'EXP1249'/'counts.json').read_text())
    added,kept=Counter(),defaultdict(Counter)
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
                added[new]+=z-a
    assert not wanted and not base and not any(prior) and not kept
    new=sum(added.values())
    unknown=sum(v for k,v in added.items() if labelled_unknown(k))
    assert new==3933 and unknown==69
    counts.update(newExtractedBytes=new,refinedExtractedBytes=0,explicitUnknownChange=unknown,
                  byLabel=added,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingResolvedFeatures']-=new
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
