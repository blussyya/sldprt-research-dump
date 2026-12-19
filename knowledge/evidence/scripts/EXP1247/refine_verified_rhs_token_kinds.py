"""Refine copied-span kinds only where a typed reference corroborates them."""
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
        if r['kind']==1 and r.get('exactGlobalTagTriple') and r['localLhsWitnesses']:
            name='localGlobalReferenceKind'
        elif r['kind']==7 and r.get('literalWrapperAndComponent'):
            name='filePropertyReferenceKind'
        else:
            continue
        p=r['end']+12
        group=wanted[r['file'][:8],r['stream'],None]
        group.add((p,p+4,'compiledBoundary.'+name,1247,('compiledBoundary.referenceFlagsUnknown','compiledOperand.fullSidePrefixUnknown')))
    return wanted


def main(proof,dest):
    wanted=request(proof)
    base={(h,i):r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1247]
    counts=json.loads((BASE/'EXP1245'/'counts.json').read_text())
    refined,kept=Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            q=wanted.pop(key,None)
            if not q:
                continue
            assert kind=='Config-N'
            current=base.pop((h,i))
            for stage in prior:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,size)
            patch=plan(current,sorted(q),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,new,_,old in patch:
                assert labelled_unknown(old) and not labelled_unknown(new)
                refined[new]+=z-a
    assert not wanted and not base and not any(prior)
    known=sum(refined.values())
    assert known==96 and not kept
    counts.update(newExtractedBytes=0,refinedExtractedBytes=known,explicitUnknownChange=-known,
                  byLabel={},refinedByLabel=refined,affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['extractedExplicitUnknown']-=known
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
