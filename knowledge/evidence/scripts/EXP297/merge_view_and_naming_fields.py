"""EXP-297. Add annotation-view bitmaps and textual naming trees."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)

    def add(sha, i, a, z, label, exp):
        assert a < z
        out[sha[:8], i, None].append([a, z, label, exp, ('outside',)])

    for sh, i, kind, code, a, x, p, z, q, w, h, stride, colors, ids in checked(295):
        assert kind == 'DisplayLists' and p == x + 16 and z == p + h * stride
        for l, r, name in (
            (a, x, 'templateCString'), (x, x + 4, 'width'),
            (x + 4, x + 8, 'height'), (x + 8, x + 12, 'rowStride'),
            (x + 12, x + 14, 'planeCount'), (x + 14, p, 'bitsPerPixel'),
            (p, z, 'pixels'), (z, q, 'idListCString'),
        ):
            add(sh, i, l, r, 'annotationView.' + name, 295)

    for sh, i, code, a, p, z, roots, nodes, hits, depth in checked(296):
        assert 4 <= p - a <= 10 and a < p < z and roots > 0 and nodes >= roots >= 1
        add(sh, i, a, p, 'displayNaming.cstringHeader', 296)
        add(sh, i, p, z, 'displayNaming.treeText', 296)
    return out, Counter()


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287,290,293)]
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
