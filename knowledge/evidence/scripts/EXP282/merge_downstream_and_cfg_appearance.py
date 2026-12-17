"""EXP-282. Add downstream prefix ranges and CMgr appearance bounds."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)

    def add(sha,i,a,z,label,exp):
        assert a <= z
        if a < z:
            out[sha[:8],i,None].append([a,z,label,exp,('outside',)])

    for sha, i, code, n, width, groups in checked(280):
        limit = 0
        for a,z,label in (
            (0,4,'firstWordUnknown'), (4,12,'earlierReleasePair'),
            (12,20,'laterReleasePair'), (20,28,'headerWordsUnknown'),
            (28,32,'timeLikeWordUnknown'), (32,36,'prefixCountUnknown'),
            (36,65,'firstClassDeclaration'),
        ):
            add(sha,i,a,z,'downstream.'+label,280)
        for role, first, _, repeats in groups:
            count = len(repeats)+1
            exact = first[-1]==count and all(r[-1]==limit+j+1 for j,r in enumerate(repeats))
            for literal, row in [(True,first),*((False,r) for r in repeats)]:
                if literal:
                    c,u,p,r,z,h,q,_ = row
                    n0=c-4
                    identifier='roleCount' if exact else 'roleCountWordUnknown'
                else:
                    n0,c,u,p,r,z,h,q,_ = row
                    identifier='repeatOrdinal' if exact else 'repeatOrdinalWordUnknown'
                assert r-p==width and z==r+1 and q==h+38
                labels = (
                    (n0,c,identifier), (c,u,'componentClassTag'), (u,p,'unitClassTag'),
                    (p,r,'unitBodyUnknown'), (r,z,'componentByteUnknown'),
                    (z,h,'referenceClassTag'), (h,h+8,'prefixPairUnknown'),
                    (h+8,h+12,'prefixVariant'), (h+12,h+20,'prefixWordsUnknown'),
                    (h+20,h+36,'prefixSentinels'), (h+36,q,'prefixTailUnknown'),
                )
                for a,b,label in labels:
                    add(sha,i,a,b,'downstream.'+label,280)
            limit += count

    for sha,i,code,ident,j,a,p,q,z,match in checked(281):
        for x,y,label in (
            (a,p,'classTag'), (p,p+12,'headerUnknown'), (p+12,q,'nameAndMaterial'),
            (q,q+32,'fourScalarFieldsUnknown'), (q+32,z,'bodyUnknown'),
            (z,z+4,'firstOrLaterWord'), (z+4,z+8,'zeroWordUnknown'),
            (z+8,z+12,'marker'), (z+12,z+20,'trailerWordsUnknown'),
        ):
            add(sha,i,x,y,'configurationAppearance.'+label,281)
    return out, Counter()

def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277)]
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
