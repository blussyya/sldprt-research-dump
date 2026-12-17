"""EXP-220. Add spline-tail copies and external geometry fields to the atlas."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write


def annotations(atlas):
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp,old=('outside',)):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,exp,old])

    curve=checked(218)
    for sha,i,_,_,_,tail,a,z,p,q,_ in curve['fit']:
        add(sha,i,tail,a,'spline.fitCopyPrefixUnknown',218)
        add(sha,i,a,z,'spline.fitCopyOrdinals',218)
        add(sha,i,z,p,'spline.fitCopyWordsUnknown',218)
        add(sha,i,p,q,'spline.fitCopyXY',218)
    for sha,i,_,_,_,tail,p,q,n,dup,word,_ in curve['frames']:
        assert q+6==n and dup and word
        add(sha,i,tail,p-5,'spline.framePrefixUnknown',218)
        add(sha,i,p-5,p-1,'spline.frameLengthPlusOne',218)
        add(sha,i,p-1,p,'spline.framePrefixFlagUnknown',218)
        add(sha,i,q,n-2,'spline.frameTailUnknown',218)
        add(sha,i,n-2,n,'spline.frameTailWord16',218)
    for sha,i,_,_,_,_,fields in checked(219):
        for a,z,k in fields:
            add(sha,i,a,z,'externalCache.'+k,219,
                ('outside','sketch.object','recovered.externalUnknown','external.handleTailUnknown'))
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217)]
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
