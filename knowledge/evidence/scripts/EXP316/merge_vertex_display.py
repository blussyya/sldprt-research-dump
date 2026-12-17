"""EXP-316. Add vertex, display curve, font, and text fields."""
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

    for sh, i, code, a, tag, start, stop, p, end, kind in checked(312):
        assert end == p + 38 and start == tag + 2
        add(sh, i, 312, 'vertexRef', (
            (a, tag, 'wrapperDeclaration'),
            (tag, start, 'componentTag'),
            (start, stop, 'componentBodyUnknown'),
            (stop, stop + 1, 'zeroByteUnknown'),
            (stop + 1, p, 'vertexDeclaration'),
            (p, p + 8, 'twoFFFFWords'),
            (p + 8, p + 12, 'kindWordUnknown'),
            (p + 12, p + 20, 'prefixUnknown'),
            (p + 20, p + 36, 'twoSentinels'),
            (p + 36, end, 'zeroWordUnknown'),
        ), ('outside', 'sketch.object', 'recovered.externalUnknown', 'configEmbedded.sketchArray'))
    for sh, i, code, header, z, end, form, *counts in checked(313):
        p = z + 8
        add(sh, i, 313, 'display' + form.capitalize(), [
            (header, z, 'stylePrefixAndString'), (z, p, 'sizeAndKind'),
            *({
                'arc': [(p, p + 24, 'startXYZ'), (p + 24, p + 48, 'endXYZ'),
                        (p + 48, p + 72, 'axisOrigin'), (p + 72, p + 96, 'axis'),
                        (p + 96, end, 'tailUnknown')],
                'triple': [(p, p + 4, 'flagUnknown'), (p + 4, p + 8, 'pointCount'),
                           (p + 8, end, 'pointTriples')],
                'path': [(p, p + 4, 'pointCount'), (p + 4, end - 4, 'pointTriples'),
                         (end - 4, end, 'tailUnknown')],
            }[form]),
        ])
    for sh, i, code, form, *points in checked(314):
        if form == 'font':
            z, a, p, end, k = points
            add(sh, i, 314, 'displayFont', (
                (z, a, 'sizeAndKind'), (a, a + 12, 'prefixUnknown'),
                (a + 12, a + 20, 'angle'), (a + 20, p, 'suffixUnknown'),
                (p, end, 'fontName'), (end, k, 'scaleWordsUnknown'),
            ))
        else:
            k, t, q, r, values, end, orient, count = points
            add(sh, i, 314, 'displayText', (
                (k, t, 'sizeAndKind'), (t, t + 24, 'anchorXYZ'),
                (t + 24, t + 28, 'flagUnknown'), (t + 28, t + 29, 'orientationFlag'),
                (t + 29, q, 'placementUnknown'),
                (q, r, 'string'), (r, values, 'advanceArrayHeader'),
                (values, end, 'advanceArray'),
            ))
    return out, Counter()


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287,290,293,297,300,303,306,310)]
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
