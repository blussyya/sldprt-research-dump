"""EXP-277. Add nested allocation ranges and the checked bend trailer fields."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)
    payload = Counter()

    def add(sha, i, a, z, name, exp):
        assert a <= z
        if a < z:
            out[sha[:8], i, None].append([a, z, name, exp, ('outside',)])

    for sha, i, code, spans, streams in checked(276):
        for a, z, kind in spans:
            if kind in ('miniStream', 'stream'):
                payload['appBytesNotAssigned'] += z-a
                continue
            name = 'nestedCompound.'+kind
            if kind in ('streamTail', 'freeSector', 'freeMini', 'miniRootTail'):
                name += 'Unknown'
            add(sha, i, a, z, name, 276)

    for sha, i, code, a, z, counter, ident, value, total, rem, signature in checked(272):
        w = z+(74 if code <= 9000 else 78)
        assert counter == z+(188 if code <= 9000 else 192)
        for j, name in enumerate(('pointIdBound', 'lineIdBound', 'arcIdWordUnknown')):
            add(sha, i, w+4*j, w+4*j+4, 'bendTrailer.'+name, 272)
        add(sha, i, counter-46, counter-42, 'bendTrailer.emptyCString', 272)
        add(sha, i, counter, counter+4, 'bendTrailer.pointUseTotalWordUnknown', 272)
    return out, payload

def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273)]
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
