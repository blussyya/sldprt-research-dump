"""Map only the pose fields corroborated in the same named configuration."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def request(proof):
    wanted=defaultdict(set)
    for r in json.loads(lzma.decompress(proof.read_bytes()))['rows']:
        if not (r['bitOriginAndNormal'] and r['bitRotationAndTranslation']):
            continue
        p,e,flag=r['at'],r['poseEnd'],r['flag']
        assert r['originResidual']<=1e-12 and r['normalResidual']<=1e-12 and not r['shifted']
        start=p-(20 if r['literal'] else 2)
        t=p+49+72*flag
        assert r['left']<=start and t+32==e<=r['end']
        fields=[(start,p,'literalClass' if r['literal'] else 'shortPoseTag'),
                (p,p+24,'originXYZ'),(p+24,p+48,'normalXYZ'),(p+48,p+49,'rotationFlag')]
        if flag:
            fields.append((p+49,t,'rotationMatrix'))
        fields.extend(((t,t+24,'translationXYZ'),(t+24,e,'unitScaleF64')))
        group=wanted[r['file'][:8],r['stream'],None]
        for a,z,name in fields:
            group.add((a,z,'indexedReferencePlanePose.'+name,1249,('outside',)))
    return wanted


def main(proof,dest):
    wanted=request(proof)
    base={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1249]
    counts=json.loads((BASE/'EXP1247'/'counts.json').read_text())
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
    assert added['indexedReferencePlanePose.rotationMatrix']==67*72 and new==10569
    counts.update(newExtractedBytes=new,refinedExtractedBytes=0,explicitUnknownChange=0,
                  byLabel=added,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingResolvedFeatures']-=new
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
