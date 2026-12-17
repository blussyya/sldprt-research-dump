"""EXP-287. Add document content lists and external-reference tail fields."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)
    head = {}

    def add(sha,i,a,z,label,exp,allowed=('outside',)):
        assert a <= z
        if a < z:
            out[sha[:8],i,None].append([a,z,label,exp,allowed])

    for sha,i,code,count,p,z,v,first,second in checked(284):
        head[sha,i] = count,v
        add(sha,i,count,count+4,'contentManager.firstListCount',284)
        add(sha,i,p,p+4,'contentManager.secondListCount',284)
        for a,b,c,ident in first:
            add(sha,i,a,b,'contentManager.configurationName',284)
            add(sha,i,b,c,'contentManager.featureName',284)
        for a,b,c,ident in second:
            add(sha,i,a,b,'contentManager.configurationName',284)
            add(sha,i,b,c,'contentManager.listStringUnknown',284)
        add(sha,i,z,z+4,'contentManager.nextConfigurationCount',284)
        add(sha,i,z+4,v,'contentManager.configurationName',284)

    for sha,i,code,size,a,q,word,cnt,e,spans in checked(283):
        count,v=head[sha,i]
        assert count==q+6
        for a0,b0,label in (
            (0,20,'declaration'), (20,a,'emptyCString'), (a,a+4,'dateWordUnknown'),
            (a+4,q,'emptyCString'), (q,count,'headerWordsUnknown'),
        ):
            add(sha,i,a0,b0,'contentManager.'+label,283)
        pos=v
        for p,z,label in spans:
            if z<=v:
                continue
            assert p>=pos
            add(sha,i,pos,p,'contentManager.gapFieldsUnknown',283)
            add(sha,i,p,z,'contentManager.'+label,283)
            pos=z
        assert pos==e and size==e+4
        add(sha,i,e,size,'contentManager.lastWordUnknown',283)

    for sha,i,code,a,p,n,z,kind,version in checked(285):
        assert n==p+52
        modes=('outside','sketch.object','recovered.externalUnknown')
        for x,y,label in (
            (0,18,'prefixUnknown'), (18,26,'signedSentinels'), (26,30,'zeroWordUnknown'),
            (30,34,'referenceRelease'), (34,52,'tailFieldsUnknown'),
        ):
            add(sha,i,p+x,p+y,'externalCStringTail.'+label,285,modes)
    return out, Counter()

def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282)]
    wanted,incoming=annotations()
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
    print(json.dumps(dict(totals=totals,added=added,overlap=conflicts,incomingOverlap=incoming,remaining=left,
                          remainingBytes={k:sum(c.values()) for k,c in left.items()},
                          namedUnknownBytes=named,deltaSHA256=write(out,result)),indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
