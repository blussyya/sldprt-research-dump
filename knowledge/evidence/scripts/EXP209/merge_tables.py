"""EXP-209. Apply the CAM and unit-table boundary checks to the atlas."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write


def annotations():
    out=defaultdict(list)

    def span(d,i,a,z,label,exp,old=('outside',)):
        assert a<=z
        if a<z:
            out[d[:8],i,None].append([a,z,label,exp,old])

    for d,_,i,j,a,w,tags,_,_ in checked(206):
        for x,z,label in [(0,8,'headerWordsUnknown'),(8,12,'versionF32'),
                          (12,a,'versionTailUnknown'),(a,a+22,'dateString'),(a+22,w,'yearString'),
                          (w+22,w+30,'documentHeaderWordsUnknown')]:
            span(d,i,x,z,'cam.'+label,206)
        for x,z,_,_ in tags:
            span(d,i,x,z,'cam.classDeclaration',206)
        for x,z,label in [(0,14,'versionHeaderUnknown'),(14,24,'versionText'),
                          (24,32,'dateHeaderUnknown'),(32,50,'dateText'),
                          (50,284,'tailUnknown')]:
            span(d,j,x,z,'camPdm.'+label,206)
    for d,i,a,q,z,w,_,decls,slots in checked(207):
        span(d,i,a,q-2,'unitTable.declaration',207)
        span(d,i,q-2,q,'unitTable.count',207)
        named=[]
        for x,y,c in decls:
            named.append((x,y,'unitTable.classDeclaration'))
        for x,y,words,name in slots:
            named.extend([(x,x+4,'unitTable.archiveWord'),(x+4,y,'unitTable.commonBodyUnknown')])
        p=q
        for x,y,label in sorted(named):
            assert x>=p
            span(d,i,p,x,'unitTable.memberTailUnknown',207)
            span(d,i,x,y,label,207)
            p=y
        span(d,i,p,z,'unitTable.memberTailUnknown',207)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205)]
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
