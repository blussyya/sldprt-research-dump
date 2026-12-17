"""EXP-260. Assign the counted relation lists found after unparsed fields."""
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

    def add(sha,i,a,z,label):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,259,('outside',)])

    def row(sha,i,code,start,end,kind,off,handles,arity):
        assert len(handles)==arity
        p=start+off
        add(sha,i,start,start+8,'locatedRelation.prefixWordsUnknown')
        add(sha,i,start+8,start+12,'locatedRelation.prefixSentinel')
        add(sha,i,start+12,p,'locatedRelation.prefixWordsUnknown')
        add(sha,i,p,p+4,'locatedRelation.kind')
        q=p+(16 if off==26 else 14)
        add(sha,i,p+4,p+6,'locatedRelation.literalTwo')
        add(sha,i,p+6,q,'locatedRelation.handlePrefixUnknown')
        for tag,slot,decl in handles:
            z=q+(6+len(decl) if decl else 2)
            add(sha,i,q,z,'locatedRelation.handleClassTag')
            add(sha,i,z,z+2,'locatedRelation.handleSlot')
            add(sha,i,z+2,z+6,'locatedRelation.handleSentinel')
            q=z+(10 if code>=7000 else 6)
            add(sha,i,z+6,q,'locatedRelation.handleTailUnknown')
        if arity==2:
            assert end-q==40
            add(sha,i,q,q+8,'locatedRelation.trailerPrefixUnknown')
            add(sha,i,q+8,q+16,'locatedRelation.trailerMinusOnes')
            add(sha,i,q+16,end,'locatedRelation.trailerValuesUnknown')
        else:
            assert end-q==6
            add(sha,i,q,end,'locatedRelation.trailerValuesUnknown')

    base=BASE/'EXP259'
    raw=lzma.decompress((base/'ranges.json.xz').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==json.loads((base/'counts.json').read_text())['rangesSHA256']
    for sha,i,code,a,p,q,z,two,three in json.loads(raw):
        assert p==a+2 and two[0][0]==p and two[-1][1]==q
        add(sha,i,a,p,'locatedRelation.twoEntityCount')
        add(sha,i,q,q+2,'locatedRelation.threeEntityCount')
        for start,end,kind,off,handles in two:
            row(sha,i,code,start,end,kind,off,handles,2)
        for start,end,kind,off,handles in three:
            row(sha,i,code,start,end,kind,off,handles,3)
        assert (three[-1][1] if three else q+2)==z
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258)]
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
