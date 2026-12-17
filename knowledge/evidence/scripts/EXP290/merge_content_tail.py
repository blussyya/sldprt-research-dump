"""EXP-290. Add content manager ID tables and parallel list rows."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)
    modes = ('outside', 'contentManager.gapFieldsUnknown',
             'contentManager.nextConfigurationCount')

    def add(sha, i, a, z, name, exp):
        assert a <= z
        if a < z:
            out[sha[:8], i, None].append([a, z, 'contentManager.' + name, exp, modes])

    for sha, i, code, start, *_ in checked(284):
        add(sha, i, 0, 20, 'declaration', 284)
        add(sha, i, 20, start, 'headerFieldsUnknown', 284)
    for row in checked(286):
        sha, i, code, z, e, third, t0, t, q, strings, tail, pairs, *_ = row
        add(sha, i, z, z + 4, 'configurationIdCount', 286)
        for a, b, p, end, ident in third:
            add(sha, i, a, b, 'configurationName', 286)
            add(sha, i, b, p, 'configurationId', 286)
        add(sha, i, e, t0, 'configurationName', 286)
        add(sha, i, t0, t, 'stringArrayDeclaration', 286)
        add(sha, i, t, t + 2, 'stringArrayCount', 286)
        for a, b in strings:
            add(sha, i, a, b, 'stringArrayEntry', 286)
        add(sha, i, q, q + 4, 'arrayTailWordUnknown', 286)
        add(sha, i, q + 4, q + 8, 'configurationPairCount', 286)
        for a, b, end, ident in pairs:
            add(sha, i, a, b, 'configurationName', 286)
            add(sha, i, b, end, 'pairStringUnknown', 286)

    for row in checked(289):
        sha, i, code, start, mid, word, names, states, rest, end = row
        add(sha, i, start, start + 12, 'parallelListHeaderWordsUnknown', 289)
        for p, prefix, groups in ((start + 12, 'name', names), (mid, 'value', states)):
            add(sha, i, p, p + 4, prefix + 'ConfigurationCount', 289)
            for a, z, config, vals in groups:
                x = vals[0][0] - 8 if vals else z - 4
                add(sha, i, a, x, 'configurationName', 289)
                add(sha, i, x, x + 4, prefix + 'RowCount', 289)
                if vals:
                    add(sha, i, x + 4, x + 8, prefix + 'RowCountRepeat', 289)
                for a0, z0, ident, *_ in vals:
                    add(sha, i, a0, a0 + 4, 'pairedRowId', 289)
                    add(sha, i, a0 + 4, z0, prefix + 'RowPayloadUnknown', 289)
        add(sha, i, word, word + 4, 'afterListWordUnknown', 289)
        for j, (a, z, items) in enumerate(rest, 1):
            add(sha, i, a, a + 4, 'tail' + str(j) + 'ListCount', 289)
            for p, q, h, e, ident in items:
                add(sha, i, p, q, 'configurationName', 289)
                add(sha, i, q, e, 'tail' + str(j) + 'RowValueUnknown', 289)
    return out, Counter()


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287)]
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
