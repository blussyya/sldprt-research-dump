"""EXP-223. Add embedded header logs and equation strings to the atlas."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
sys.path.insert(0,str(BASE/'EXP210'))
from header_logs import declare


def annotations(atlas):
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp):
        assert a<=z
        if a<z:
            old=('outside','style.moRelMgr_c','appearance.bodyUnknown') if exp==222 else ('outside',)
            out[sha[:8],i,None].append([a,z,label,exp,old])

    for sha,i,a,p,fields,q,_ in checked(221):
        for x,y,k in fields:
            add(sha,i,x,y,'configHeader.'+k,221)
        assert p+8==q
        add(sha,i,p,p+4,'configHeader.historyWord',221)
        add(sha,i,p+4,q,'configHeader.idWordUnknown',221)

    size=len(declare('moRelMgr_c'))
    side=len(declare('moRelEquationSide_c'))
    for sha,i,a,p,rows,modern in checked(222)['ranges']:
        add(sha,i,a,a+size,'equation.managerDeclaration',222)
        add(sha,i,a+size,p,'equation.managerCount',222)
        for j,(x,y,z,_) in enumerate(rows):
            add(sha,i,x,y,'equation.classDeclaration' if j==0 else 'equation.classReference',222)
            add(sha,i,y,z,'equation.expressionCString',222)
            if modern:
                q=z+6
                w=q+(side if j==0 else 2)
                add(sha,i,z,q,'equation.sideHeaderWordsUnknown',222)
                add(sha,i,q,w,'equation.sideClassTag',222)
                add(sha,i,w,w+2,'equation.firstSideItemCount',222)
            else:
                add(sha,i,z,z+2,'equation.legacyTailWordUnknown',222)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220)]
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
