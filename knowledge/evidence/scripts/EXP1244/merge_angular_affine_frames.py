"""Add the checked angular display frame and its identity tail."""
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
    result=json.loads(lzma.decompress(proof.read_bytes()))
    for r in result['rows']:
        a,z=r['start'],r['end']
        if r['kind']=='affine':
            if not r['passOrigin']:
                continue
            p,k=r['pointAt'],r['at']
            assert p==z-192 and k==z-115 and not r['controls']['otherSlot']
            where=[(p,p+24,'originXYZ'),(p+24,p+48,'originCopyXYZ'),
                   (p+48,p+72,'otherPointUnknown')] if r['copies'] else [
                   (p,p+48,'priorPointWordsUnknown'),(p+48,p+72,'originXYZ')]
            where += [(p+72,k,'beforeFrameFlagsUnknown'),(k,k+72,'orthonormal3x3'),
                      (k+72,k+96,'translationXYZ'),(k+96,k+104,'unitScaleF64')]
        else:
            assert z==a+228
            where=[(a,a+4,'emptyCString'),(a+4,a+6,'followingShortTag'),
                   (a+6,a+84,'beforeIdentityUnknown'),(a+84,a+156,'identity3x3'),
                   (a+156,a+188,'afterIdentityUnknown'),(a+188,a+212,'twoOneFieldsUnknown'),
                   (a+212,z,'emptyCStringRun')]
        for lo,hi,label in where:
            wanted[r['file'][:8],r['stream'],None].add((lo,hi,'angularDisplayFrame.'+label,1244,('outside',)))
    return wanted


def main(proof,dest):
    wanted=request(proof)
    base={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1244]
    counts=json.loads((BASE/'EXP1243'/'counts.json').read_text())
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
    assert added['angularDisplayFrame.orthonormal3x3']==202*72
    assert added['angularDisplayFrame.identity3x3']==142*72
    new=sum(added.values())
    unknown=sum(v for k,v in added.items() if labelled_unknown(k))
    counts.update(newExtractedBytes=new,refinedExtractedBytes=0,explicitUnknownChange=unknown,
                  byLabel=added,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingResolvedFeatures']-=new
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
