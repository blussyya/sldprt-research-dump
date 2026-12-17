"""EXP-320. Add component appearances and repeated topology links."""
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

    for row in checked(317):
        (sh, i, code, _, _, last, base, base_end, name, name_end,
         texture, texture_end, detail, detail_end, pair, tail, end,
         limit, leading) = row
        assert end <= limit and detail_end + 68 == pair and tail == pair + 8
        allowed = ('outside', 'bodyProperty.appearanceValuesUnknown',
                   'configurationAppearance.bodyUnknown', 'appearance.bodyUnknown')
        spans = [
            (last, last + 16, 'prefixUnknown'),
            (last + 16, last + 20, 'mode'),
        ]
        if leading:
            aux, aux_end = leading
            spans.extend([
                (last + 20, last + 36, 'repeatedDoublesUnknown'),
                (last + 36, aux, 'extendedPrefixUnknown'),
                (aux, aux_end, 'auxiliaryCString'),
                (aux_end, base, 'extendedSuffixUnknown'),
            ])
        else:
            spans.append((last + 20, base, 'compactPrefixUnknown'))
        spans.extend([
            (base, base_end, 'propertyCString'),
            (base_end, name, 'appearancePrefixUnknown'),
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
        add(sh, i, 317, 'propertyAppearance', spans, allowed)
    for sh, i, code, offsets, ids in checked(318):
        assert len(offsets) == len(ids)
        p = 0
        for increment in offsets:
            p += increment
            add(sh, i, 318, 'copiedNamingLink', (
                (p, p + 2, 'shortTag'),
                (p + 2, p + 4, 'documentSlot'),
                (p + 4, p + 8, 'featureId'),
                (p + 8, p + 12, 'savedSecond'),
            ), ('outside', 'sketch.object', 'recovered.externalUnknown',
                'topologyNaming.linkUnknown'))
    return out, Counter()


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287,290,293,297,300,303,306,310,316)]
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
