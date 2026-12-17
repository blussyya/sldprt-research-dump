"""EXP-205. Add the feature-node and native-curve spans to the atlas."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out=defaultdict(list)

    def span(d,i,a,z,label,n,old=('outside','feature.tail')):
        assert a<=z
        if a<z:
            out[d[:8],i,None].append([a,z,label,n,old])

    for d,i,a,h,p,z,n,details,_ in checked(201):
        start,count=details[5],details[7]
        assert 0<=start<start+count<=n and p+8*n==z
        span(d,i,p+8*start,p+8*(start+count),'spline.weightArray',201,
             ('spline.extraValuesUnknown',))
    for d,i,a,h,p,x,z,j,*_ in checked(202):
        span(d,i,x-5,x-1,'spline.localFrameLengthWord',202)
        span(d,i,z+4,z+6,'spline.localFrameTrailerMarker',202)

    def fields(d,i,p,t,end,n):
        for a,z,label in [(p,p+21,'fixedPrefixUnknown'),(p+21,p+29,'firstReleasePair'),
                          (p+29,p+33,'laterRelease'),(p+33,p+41,'laterWordUnknown'),
                          (p+41,p+45,'laterDateCode'),(p+45,p+47,'wordUnknown'),
                          (p+47,t,'string'),(t,t+42,'tailUnknown'),
                          (t+42,t+46,'tailSentinel'),(t+46,t+54,'highLowFileTime'),
                          (t+54,end,'tailMarker')]:
            span(d,i,a,z,'featureNode.'+label,n)

    for d,i,a,z,q,p,t,end,*_ in checked(203):
        span(d,i,z,p,'featureNode.childPrefixUnknown',203)
        fields(d,i,p,t,end,203)

    for d,i,a,z,label,q,p,t,end,ident,children,_ in checked(204):
        span(d,i,z,q,'featureNode.variantPrefixUnknown',204)
        span(d,i,q,q+2,'featureNode.childCount',204)
        for a,b,_ in children:
            span(d,i,a,b,'featureNode.childReference',204)
        fields(d,i,p,t,end,204)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(v,'delta')} for v in (194,200)]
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
