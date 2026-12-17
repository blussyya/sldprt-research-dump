"""EXP-263. Add single-entity relation lists and verified relation variants."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
def annotations():
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,exp,('outside',)])

    def row(sha,i,code,start,end,kind,off,handles,arity,exp,special=None):
        assert len(handles)==arity
        p=start+off
        A=lambda a,z,name:add(sha,i,a,z,'locatedRelation.'+name,exp)
        A(start,start+8,'prefixWordsUnknown')
        A(start+8,start+12,'prefixSentinel')
        A(start+12,p,'prefixWordsUnknown')
        A(p,p+4,'kind')
        q=p+(16 if off==26 else 14)
        A(p+4,p+6,'variantWordUnknown')
        A(p+6,q,'handlePrefixUnknown')
        for tag,slot,decl in handles:
            z=q+(6+len(decl) if decl else 2)
            A(q,z,'handleClassTag')
            A(z,z+2,'handleSlot')
            A(z+2,z+6,'handleSentinel')
            q=z+(10 if code>=7000 else 6)
            A(z+6,q,'handleTailUnknown')
        if special is not None:
            state,helper=special
            assert arity==2
        else:
            state,helper=2,None
        if helper is not None:
            pre,arr,n,tail,items=helper
            assert pre==q and end-tail==34 and len(items)==2
            A(pre,arr,'helperPrefixUnknown')
            A(arr,n,'helperArrayClassTag')
            A(n,n+2,'helperArrayCount')
            for a,p,z,t,_ in items:
                A(a,p,'helperItemTag')
                if t:
                    assert z-p==18
                    A(p,p+16,'helperXYUnknown')
                    A(p+16,z,'helperWordUnknown')
                else:
                    assert p==z
            A(tail,tail+2,'helperTrailerWordUnknown')
            A(tail+2,tail+10,'trailerMinusOnes')
            A(tail+10,end,'trailerValuesUnknown')
        elif arity==2:
            assert end-q==40
            A(q,q+8,'trailerPrefixUnknown')
            A(q+8,q+16,'trailerMinusOnes')
            A(q+16,end,'trailerValuesUnknown')
        elif arity==3:
            assert end-q==6
            A(q,end,'trailerValuesUnknown')
        else:
            assert end==q

    for sha,i,code,a,q,rs in checked(261):
        add(sha,i,a,a+2,'locatedRelation.oneEntityCount',261)
        assert rs[0][0]==a+2 and rs[-1][1]==q
        for start,end,kind,off,handles in rs:
            row(sha,i,code,start,end,kind,off,handles,1,261)

    for sha,i,code,a,p,q,z,two,three,special in checked(262):
        assert p==a+2 and two[0][0]==p and two[-1][1]==q
        ext={a:(state,h) for a,q,k,state,h in special}
        add(sha,i,a,p,'locatedRelation.twoEntityCount',262)
        add(sha,i,q,q+2,'locatedRelation.threeEntityCount',262)
        for start,end,kind,off,handles in two:
            row(sha,i,code,start,end,kind,off,handles,2,262,ext.pop(start,None))
        for start,end,kind,off,handles in three:
            row(sha,i,code,start,end,kind,off,handles,3,262)
        assert not ext and (three[-1][1] if three else q+2)==z
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260)]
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
