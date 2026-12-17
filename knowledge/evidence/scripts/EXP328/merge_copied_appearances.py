"""EXP-328. Locate repeated appearance fields in four archives."""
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

    for sh, i, code, start, p, first, second, t, offsets, lead, decl in checked(327):
        b, b_end, name, name_end, texture, texture_end, detail, detail_end, pair, tail, end = offsets
        assert p == start + 12 and t == second + 32 and tail == pair + 8
        allowed = ('outside', 'bodyProperty.appearanceValuesUnknown',
                   'configurationAppearance.bodyUnknown', 'appearance.bodyUnknown')
        spans = [
            (start, start + 4, 'initialRGB'),
            (start + 4, p, 'prefixWordsUnknown'),
            (p, first, 'firstCString'),
            (first, second, 'secondCString'),
            (second, t, 'fourScalarFieldsUnknown'),
            (t, t + 16, 'prefixUnknown'),
            (t + 16, t + 20, 'mode'),
        ]
        if lead:
            aux, aux_end = lead
            spans.extend([
                (t + 20, t + 36, 'repeatedDoublesUnknown'),
                (t + 36, aux, 'extendedPrefixUnknown'),
                (aux, aux_end, 'auxiliaryCString'),
                (aux_end, b, 'extendedSuffixUnknown'),
            ])
        else:
            spans.append((t + 20, b, 'compactPrefixUnknown'))
        spans.extend([
            (b, b_end, 'propertyCString'),
            (b_end, name, 'appearancePrefixUnknown'),
            (name, name_end, 'appearanceName'),
            (name_end, name_end + 1, 'appearanceFlag'),
            (name_end + 1, name_end + 5, 'packedRGB'),
            (name_end + 5, texture, 'texturePrefixUnknown'),
            (texture, texture_end, 'textureCString'),
            (texture_end, detail, 'detailPrefixUnknown'),
            (detail, detail_end, 'detailCString'),
            (detail_end, pair - 8, 'detailNumbersUnknown'),
            (pair - 8, pair, 'f32NinetyAndOne'),
            (pair, tail, 'repeatedF32Unknown'),
            (tail, end, 'tailCString'),
        ])
        add(sh, i, 327, 'copiedAppearance', spans, allowed)
    return out, Counter()


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287,290,293,297,300,303,306,310,316,320,323)]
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
