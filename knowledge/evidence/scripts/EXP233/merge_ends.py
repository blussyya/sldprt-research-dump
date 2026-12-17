"""EXP-233. Map the checked extrusion end-condition fields."""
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

    rows=json.loads((BASE/'EXP232'/'results.json').read_text())['rows']
    for sha,i,code,ident,a,p,stop,condition,word,flag,scalars,_,depths,legacy in rows:
        assert a<p<p+24<stop and p-a in (2,17)
        add(sha,i,a,p,'endSpec.tag',232)
        add(sha,i,p,p+2,'endSpec.prefixUnknown',232)
        add(sha,i,p+2,p+3,'endSpec.modeByte',232)
        add(sha,i,p+3,p+16,'endSpec.prefixTailUnknown',232)
        add(sha,i,p+16,p+20,'endSpec.condition',232)
        add(sha,i,p+20,p+24,'endSpec.suffixUnknown',232)
        if condition==1:
            assert stop==p+28 and not scalars
            add(sha,i,p+24,stop,'endSpec.nullDimensions',232)
        for x,y in scalars:
            assert y-x==8 and y<=stop
            add(sha,i,x,y,'endSpec.depthMetres',232)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229)]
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
