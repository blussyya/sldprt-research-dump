"""EXP-332. Locate configuration tails and external document fields."""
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

    for sh, i, code, a, end, strings in checked(329):
        allowed = ('outside', 'configurationAppearance.bodyUnknown', 'appearance.bodyUnknown')
        spans = []
        p = a
        for q, stop, length in strings:
            spans.extend([(p, q, 'interveningUnknown'), (q, stop, 'cstring')])
            p = stop
        spans.append((p, end, 'tailUnknown'))
        add(sh, i, 329, 'configurationAppearanceTail', spans, allowed)

    for sh, i, code, a, p, handles, header, strings, config, end in checked(330):
        allowed = ('outside', 'recovered.externalUnknown', 'sketch.object')
        spans = [(a, p, 'classDeclaration')]
        for j, (st, z, *body) in enumerate(handles):
            spans.append((st, z, 'handleTag' + str(j + 1)))
            if body:
                spans.append((z, body[0], 'handleString' + str(j + 1)))
        spans.extend([
            (header, header + 1, 'headerFlag'),
            (header + 1, header + 3, 'zeroWordUnknown'),
            (header + 3, header + 7, 'stampWordUnknown'),
        ])
        p = header + 7
        for q, z in strings:
            assert p == q
            spans.append((q, z, 'inlineString'))
            p = z
        spans.extend([(p, config, 'precedingFieldsUnknown'), (config, end, 'configurationString')])
        add(sh, i, 330, 'externalDocument', spans, allowed)

    for sh, i, code, a, q, p, z, witness in checked(331):
        assert q - a == 13
        add(sh, i, 331, 'copiedExternalDocument', [
            (a, a + 2, 'shortClassTag'),
            (a + 2, a + 4, 'firstHandleReference'),
            (a + 4, a + 6, 'secondHandleReference'),
            (a + 6, a + 7, 'flag'),
            (a + 7, a + 9, 'zeroWordUnknown'),
            (a + 9, q, 'stampWordUnknown'),
            (q, p, 'copiedPrefix'),
            (p, z, 'configurationString'),
        ], ('outside', 'recovered.externalUnknown', 'sketch.object'))
    return out, Counter()


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287,290,293,297,300,303,306,310,316,320,323,328)]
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
