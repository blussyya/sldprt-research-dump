"""EXP-323. Add counted and recursive naming fields."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)
    def add(sh, i, exp, family, spans, allowed=('outside',)):
        for p, z, name in spans:
            assert p <= z
            if p != z:
                out[sh[:8], i, None].append([p, z, family + '.' + name, exp, allowed])

    for sh, i, code, a, end, n, ident in checked(319):
        assert end == a + 20 * n
        allowed = ('outside', 'sketch.object', 'recovered.externalUnknown',
                   'topologyNaming.linkUnknown')
        spans = [(a, a + 4, 'itemCount')]
        pos = a + 4
        for ordinal in range(n):
            repeat = ordinal > 0
            spans.extend([
                (pos, pos + 2, 'shortClassTag'),
                (pos + 2, pos + 4, 'archiveContext'),
                (pos + 4, pos + 6, 'shortLinkTag'),
                (pos + 6, pos + 8, 'documentSlot'),
                (pos + 8, pos + 12, 'featureId'),
                (pos + 12, pos + 16, 'savedSecond'),
            ])
            if repeat:
                spans.append((pos + 16, pos + 20, 'ordinal'))
            pos += 20 if repeat else 16
        assert pos == end
        add(sh, i, 319, 'countedNamingList', spans, allowed)

    for sh, i, code, a, end, widths, stats, rows in checked(321):
        allowed = ('outside', 'sketch.object', 'recovered.externalUnknown',
                   'topologyNaming.linkUnknown')
        spans = [(a, a + 4, 'itemCount'), (end, end + 2, 'followingCount')]
        for p, body, stop, depth, tag, feature, child, ordinal in rows:
            assert body == p + 16
            spans.extend([
                (p, p + 2, 'shortClassTag'),
                (p + 2, p + 4, 'archiveContext'),
                (p + 4, p + 6, 'shortLinkTag'),
                (p + 6, p + 8, 'documentSlot'),
                (p + 8, p + 12, 'featureId'),
                (p + 12, body, 'savedSecond'),
            ])
            if child is not None:
                spans.append((stop - 4, stop, 'ordinal'))
            elif stop - body == 4:
                spans.append((body, stop, 'shortLeafValueUnknown'))
            else:
                assert stop - body == 12
                spans.extend([
                    (body, body + 4, 'longLeafValueUnknown'),
                    (body + 4, stop, 'longLeafSentinels'),
                ])
        add(sh, i, 321, 'branchingNamingList', spans, allowed)
    return out, Counter()


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287,290,293,297,300,303,306,310,316,320)]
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
