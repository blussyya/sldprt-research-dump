"""Place copied face suffixes that pass the same-archive class check."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def main(source,dest):
    proof=json.loads(lzma.decompress(source.read_bytes()))
    wanted=defaultdict(list)
    for r in proof['rows']:
        a,z=r['at'],r['end']
        assert z<=r['gapEnd']
        typ=int(r['classKind'].split(':')[1])
        label=f'checkedCopiedName.sameArchiveType{typ}Suffix'
        wanted[r['file'][:8],r['stream'],None].append((a,z,label,1277,('outside',)))
    prior=[{(h,i,j):p for h,i,j,p in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1277]
    base={(h,i):p for h,i,p in read(186,'ledger') if (h,i,None) in wanted}
    C=json.loads((BASE/'EXP1276'/'counts.json').read_text())
    A,F=Counter(),defaultdict(Counter)
    changes=[]
    for sha,(_,_,_,_,ss) in read(186,'atlas').items():
        h=sha[:8]
        for i,(kind,n,_) in enumerate(ss):
            k=h,i,None
            q=wanted.pop(k,None)
            if not q:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            p=base.pop((h,i))
            for old in prior:
                if x:=old.pop(k,None):
                    p=merge(p,x,n)
            D=plan(p,sorted(q),F)
            if D:
                changes.append([*k,D])
            for a,z,k,_,old in D:
                assert old=='outside'
                A[k]+=z-a
    assert not wanted and not base and not any(prior)
    n=sum(A.values())
    assert n+sum(sum(q.values()) for q in F.values())==proof['totals']['acceptedBytes']
    C.update(newExtractedBytes=n,refinedExtractedBytes=0,proposedExtractedBytes=proof['totals']['acceptedBytes'],
             explicitUnknownChange=0,affectedStreams=len(changes),byLabel=A,refinedByLabel={},conflicts=F,
             deltaSHA256=write(dest,sorted(changes)))
    C['remainingBytes']['extracted']-=n
    C['remainingResolvedFeatures']-=n
    print(json.dumps(C,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
