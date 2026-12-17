"""EXP-360. Add repeated reference-dimension spans and rotation frames."""
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,339)]
from extend import checked,merge,plan,read,write
from version_coverage import DELTAS


def main(out):
    files=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None}
              for n in (*DELTAS,345,348,351,354,356)]
    want=defaultdict(list)
    for d,i,c,p,rows in checked(358):
        for a,z,k in rows:
            want[d[:8],i].append((a,z,'referenceDisplay.'+k,358,('outside',)))
    for d,i,p,a,z in checked(359):
        assert z-a==72
        want[d[:8],i].append((a,z,'referenceDisplay.rotationFrame',359,('outside',)))
    prev=json.loads((BASE/'EXP356/counts.json').read_text())['remainingBytes']
    edits=[]
    new=Counter()
    left=Counter()
    conflicts=defaultdict(Counter)
    for sha,(code,_,_,_,ss) in files.items():
        for i,(kind,n,parts) in enumerate(ss):
            key=(sha[:8],i)
            prior=ledger.pop(key)
            for d in deltas:
                prior=merge(prior,d.pop(key,[]),n)
            patch=plan(prior,want.pop(key,[]),conflicts)
            if patch:
                edits.append([*key,None,patch])
            for a,z,k,exp,_ in patch:
                new[exp]+=z-a
            for a,z,k,*_ in merge(prior,patch,n):
                if k=='outside':
                    left[kind]+=z-a
    assert not ledger and not want and not any(deltas)
    assert prev['extracted']==sum(new.values())+sum(left.values())
    edits.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),newBytes=new,overlap=conflicts,
                          remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=prev['expanded'])),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
