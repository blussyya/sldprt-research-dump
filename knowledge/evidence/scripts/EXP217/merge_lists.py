"""EXP-217. Apply the counted sketch dimension and relation walks to the atlas."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write


def annotations(atlas):
    out=defaultdict(list)

    def add(sha,i,a,z,label):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,216,('outside',)])

    for sha,i,a,z,p,dims,rels in checked(216):
        before=z+30
        prefix=14 if atlas[sha][0]<10000 else 12
        for x,y,rows in dims:
            assert x==before
            add(sha,i,x,x+2,'sketchDimension.listCount')
            before=x+2
            for start,at,o,q,end,*_ in rows:
                assert start==before
                for u,v,k in [(start,at,'parameterPrefixUnknown'),(at,at+8,'valueF64'),
                              (at+8,o,'afterParameterUnknown'),(o,o+4,'typeWord'),
                              (o+4,o+6,'handleCount'),(o+6,o+8,'valueFlag'),
                              (o+8,o+prefix,'handlePrefixUnknown'),(o+prefix,q,'handles'),
                              (q,end,'dimensionTailUnknown')]:
                    add(sha,i,u,v,'sketchDimension.'+k)
                before=end
            assert before==y
        for x,y,_,rows in rels:
            assert x==before
            add(sha,i,x,x+2,'sketchRelation.listCount')
            before=x+2
            for start,end,_,typ,*_ in rows:
                assert before==start
                # EXP-193 supplies the type offset and checked handle width.
                for u,v,k in [(start,start+typ,'prefixFieldsUnknown'),(start+typ,start+typ+4,'typeWord'),
                              (start+typ+4,end,'handleBlock')]:
                    add(sha,i,u,v,'sketchRelation.'+k)
                before=end
            assert before==y
        assert before==p
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215)]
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
