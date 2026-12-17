"""EXP-238. Map annotation views and display body property prefixes."""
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

    for sha,i,kind,a,n,x,q,z,flag,idx in checked(234):
        if z-q>=89:
            add(sha,i,q+85,q+89,'view.number',237,('view.tailUnknown',))

    for sha,i,a,seq,p,z,fields,display in checked(236):
        add(sha,i,a,seq[0][0],'bodyProperty.declaration',236)
        for j,(x,q,w) in enumerate(seq):
            if j:
                assert x-seq[j-1][2]==2
                add(sha,i,x-2,x,'bodyProperty.classReference',236)
            add(sha,i,x,q,'bodyProperty.prefixWordsUnknown',236)
            add(sha,i,q,w,'bodyProperty.nextOrdinal',236)
        add(sha,i,p,z,'bodyProperty.nameCString',236)
        if fields is not None:
            a,q,x,w,t,end=fields
            add(sha,i,z,q,'bodyProperty.appearanceSelectionUnknown',236)
            add(sha,i,q,x,'bodyProperty.appearanceTag',236)
            add(sha,i,x,x+12,'bodyProperty.appearanceWordsUnknown',236)
            add(sha,i,x+12,t,'bodyProperty.appearanceNames',236)
            add(sha,i,t,end,'bodyProperty.appearanceValuesUnknown',236)

    for sha,i,start,a,rows,p,z,kind in checked(237):
        add(sha,i,start,a,'annotationView.groupCount',237)
        for j,(f,n,x,q,end,stop,flag,id) in enumerate(rows):
            assert q==x+1+72*flag
            add(sha,i,f,n,'annotationView.declaration' if j==0 else 'annotationView.classReference',237)
            add(sha,i,n,x,'annotationView.nameCString',237)
            add(sha,i,x,x+1,'annotationView.rotationFlag',237)
            add(sha,i,x+1,q,'annotationView.rotationMatrix',237)
            add(sha,i,q,q+85,'annotationView.basePrefixUnknown',237)
            add(sha,i,q+85,q+89,'annotationView.number',237)
            add(sha,i,q+89,end,'annotationView.baseSuffixUnknown',237)
            add(sha,i,end,stop,'annotationView.extraUnknown',237)
        add(sha,i,p,z,'annotationView.groupTrailerUnknown',237)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235)]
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
