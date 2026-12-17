"""EXP-345. Locate display point tables and longer dimension tails."""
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
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None} for n in DELTAS]
    want=defaultdict(list)
    for sha,i,code,a,z,form,spans in checked(342):
        for p,q,name in spans:
            assert a<=p<q<=z
            want[sha[:8],i].append((p,q,'dimensionTail.'+name,342,('outside',)))
    for sha,i,code,a,q,z,n in checked(343):
        assert q-a==8+28*n
        assert z-q==(24 if code>=16000 else 8)
        w=want[sha[:8],i]
        allowed=('outside',)
        w.extend(((a,a+8,'indexedDisplay.header',343,allowed),
                  (a+8,q,'indexedDisplay.rows',343,allowed)))
        if z-q==24:
            w.append((q,q+16,'indexedDisplay.extendedTailUnknown',343,allowed))
        w.append((z-8,z,'indexedDisplay.sentinel',343,allowed))
    result=[]
    by_exp=Counter()
    left=Counter()
    overlap=defaultdict(Counter)
    for sha,(_,_,_,_,ss) in files.items():
        for i,(kind,n,parts) in enumerate(ss):
            key=(sha[:8],i)
            prior=ledger.pop(key)
            for d in deltas:
                prior=merge(prior,d.pop(key,[]),n)
            new=plan(prior,want.pop(key,[]),overlap)
            if new:
                result.append([*key,None,new])
            for a,z,label,exp,_ in new:
                by_exp[exp]+=z-a
            for a,z,t,*_ in merge(prior,new,n):
                if t=='outside':
                    left[kind]+=z-a
    assert not want and not ledger and all(not d for d in deltas)
    prev=json.loads((BASE/'EXP341/counts.json').read_text())['remainingBytes']
    assert prev['extracted']==sum(left.values())+sum(by_exp.values())
    result.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,result),newBytes=by_exp,overlap=overlap,
                          remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=prev['expanded'])),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
