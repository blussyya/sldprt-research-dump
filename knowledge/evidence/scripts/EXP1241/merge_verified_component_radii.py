"""Add only component tails with independently verified native radii."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def request(source):
    wanted=defaultdict(set)
    report=json.loads(lzma.decompress(source.read_bytes()))
    assert report['counts']['0shift']==report['counts']['0plusMicron']==0
    for r in report['rows']:
        hit=r['results'][0]
        if not hit['freshMatches']:
            continue
        assert hit['fresh'] and not hit['shiftHits'] and not hit['valueShiftLater']
        a=r['at']
        group=wanted[r['file'][:8],r['stream'],None]
        for start,end,label in ((a-4,a,'prefixWordUnknown'),(a,a+8,'filletRadiusF64'),
                                (a+8,a+10,'outerShortTagUnknown')):
            group.add((start,end,'filletComponentTail.'+label,1241,('outside',)))
    return wanted


def main(proof,dest):
    wanted=request(proof)
    base={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1241]
    counts=json.loads((BASE/'EXP1240'/'counts.json').read_text())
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
    assert added['filletComponentTail.filletRadiusF64']==467*8
    new=sum(added.values())
    unknown=sum(n for k,n in added.items() if labelled_unknown(k))
    counts.update(newExtractedBytes=new,refinedExtractedBytes=0,explicitUnknownChange=unknown,
                  byLabel=added,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingResolvedFeatures']-=new
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
