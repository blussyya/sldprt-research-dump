"""EXP-241. Map the light lists and their confirmed configuration copies."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
def annotations():
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp,replace=()):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,exp,('outside',*replace)])

    copied=set()
    for sha,i,start,a,rows in checked(240):
        add(sha,i,start,a,'light.count',240)
        assert start+2==a and rows[0][0]==a
        for a,p,q,z,stop,kind,copy in rows:
            add(sha,i,a,p,'light.classTag',240)
            add(sha,i,p,p+24,'light.intensityValues',240)
            add(sha,i,p+24,p+28,'light.colorWord',240)
            add(sha,i,p+28,p+44,'light.prefixWordsUnknown',240)
            add(sha,i,p+44,q,'light.primaryName',240)
            add(sha,i,q,z,'light.secondaryName',240)
            add(sha,i,z,stop,'light.tailUnknown',240)
            if copy is None:
                continue
            ci,x,y=copy
            assert x+44==y
            if (sha,ci,x,y) not in copied:
                add(sha,ci,x,x+24,'lightCopy.intensityValues',240)
                add(sha,ci,x+24,x+28,'lightCopy.colorWord',240)
                add(sha,ci,x+28,y,'lightCopy.prefixWordsUnknown',240)
                copied.add((sha,ci,x,y))
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238)]
    wanted=annotations()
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
