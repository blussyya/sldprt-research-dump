"""EXP-227. Add embedded sketch arrays and plane placements to the atlas."""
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

    for sha,i,_,a,z,*_ in checked(224):
        add(sha,i,a,z,'configEmbedded.sketchArray',224)

    for sha,i,a,p,q,t,x,z,_,_,flag,_ in checked(225):
        def put(a,z,label):
            replace=('sketch.object','recovered.externalUnknown') if not label.endswith('Unknown') else ()
            add(sha,i,a,z,'refPlanePose.'+label,225,replace)

        assert x==t+15+flag*72 and z==x+39
        put(a,p,'refTag')
        put(p,q,'compTag')
        put(q,q+4,'compKind')
        put(q+4,t,'compBodyUnknown')
        put(t,t+4,'planeFeatureId')
        put(t+4,t+14,'headerUnknown')
        put(t+14,t+15,'rotationFlag')
        put(t+15,x,'rotationMatrix')
        put(x,x+24,'translation')
        put(x+24,x+32,'scale')
        put(x+32,z,'tailUnknown')

    for sha,i,a,p,x,z,flag in checked(226):
        def put(a,z,label):
            replace=('sketch.object','recovered.externalUnknown') if not label.endswith('Unknown') else ()
            add(sha,i,a,z,'facePlanePose.'+label,226,replace)

        assert x==p+49+flag*72 and z==x+65
        put(a,p,'declaration')
        put(p,p+24,'origin')
        put(p+24,p+48,'normal')
        put(p+48,p+49,'rotationFlag')
        put(p+49,x,'rotationMatrix')
        put(x,x+24,'translation')
        put(x+24,x+32,'scale')
        put(x+32,z,'tailUnknown')
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223)]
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
