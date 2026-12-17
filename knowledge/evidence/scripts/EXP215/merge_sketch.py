"""EXP-215. Add sketch chain and dimension record ranges to the byte atlas."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write


def annotations(atlas):
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,exp,('outside',)])

    for sha,i,a,p,t,z,*_ in checked(213):
        for a2,z2,k in [(a,p,'tag'),(p,p+2,'count'),(p+2,t,'orderedPNumbers'),
                        (t,t+2,'tailFlag'),(t+2,t+6,'ordinalWord'),(t+6,z,'tailUnknown')]:
            add(sha,i,a2,z2,'sketchChain.'+k,213)

    dims=checked(214)
    for sha,i,a,s,at,o,z,*_ in dims['ranges']:
        prefix=14 if atlas[sha][0]<10000 else 12
        for p,q,k in [(a,s,'declaration'),(s,s+4,'objectWordUnknown'),
                      (s+4,at,'parameterPrefixUnknown'),(at,at+8,'valueF64'),
                      (at+8,o,'afterParameterUnknown'),(o,o+4,'typeWord'),
                      (o+4,o+6,'handleCount'),(o+6,o+8,'valueFlag'),
                      (o+8,o+prefix,'handlePrefixUnknown'),(o+prefix,z,'handles')]:
            add(sha,i,p,q,'sketchDimension.'+k,214)
    seen=set()
    for sha,i,_,_,_,_,_,_,_,at,*_ in dims['pairs']:
        if (sha,i,at) not in seen:
            seen.add((sha,i,at))
            add(sha,i,at,at+8,'sketchDimension.valueF64',214)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212)]
    wanted=annotations(atlas)
    conflicts=defaultdict(Counter)
    result=[]
    left=defaultdict(Counter)
    named=Counter()
    added=defaultdict(Counter)
    totals=Counter(files=len(atlas),streams=len(ledger))

    def layer(sha,i,j,k,n,initial):
        key=(sha[:8],i,j)
        prior=initial
        for old in stack:
            prior=merge(prior,old.pop(key,[]),n)
        edit=plan(prior,wanted.pop(key,[]),conflicts)
        if edit:
            result.append([*key,edit])
        kind='extracted' if j is None else 'expanded'
        for a,z,label,exp,old_label in edit:
            added[exp][kind if old_label=='outside' else old_label]+=z-a
        for a,z,label,*_ in merge(prior,edit,n):
            if label=='outside':
                left[kind][k]+=z-a
            if label.lower().endswith('unknown') or label=='sketch.object':
                named[label]+=z-a
        totals[kind]+=n

    for sha,(_,_,size,_,streams) in atlas.items():
        totals['physical']+=size
        for i,(kind,n,parts) in enumerate(streams):
            layer(sha,i,None,kind,n,ledger[sha[:8],i])
            for j,part in enumerate(parts):
                layer(sha,i,j,kind,part[4],part[-1])
    assert not wanted and all(not old for old in stack)
    result.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    print(json.dumps(dict(totals=totals,added=added,overlap=conflicts,remaining=left,
                          remainingBytes={k:sum(c.values()) for k,c in left.items()},
                          namedUnknownBytes=named,deltaSHA256=write(out,result)),indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
