"""EXP-267. Add checked external-object ranges to the original atlas."""
import gzip
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def compressed(exp, ranges='ranges', counts='counts', xz=False):
    folder = BASE/f'EXP{exp}'
    path = folder/(ranges+('.json.xz' if xz else '.json.gz'))
    raw = (lzma if xz else gzip).decompress(path.read_bytes())
    expected = json.loads((folder/(counts+'.json')).read_text())['rangesSHA256']
    assert hashlib.sha256(raw).hexdigest() == expected
    return json.loads(raw)


def annotations():
    out = defaultdict(list)
    lists = defaultdict(list)
    components = set()
    overlap = Counter()

    def add(sha, i, a, z, name, exp):
        assert a <= z
        if a < z:
            out[sha[:8], i, None].append([a, z, name, exp, ('outside',)])

    def within(sha, i, a, z, label):
        if any(x < z and a < y for x, y in lists[sha, i]):
            assert any(x <= a and z <= y for x, y in lists[sha, i])
            overlap[label] += 1
            return True
        return False

    def prefix(sha, i, h, end, exp):
        assert end == h+38
        for a, z, name in (
            (0, 8, 'prefixWordsUnknown'), (8, 12, 'prefixVariant'),
            (12, 16, 'prefixFlagsUnknown'), (16, 20, 'notNativeIdUnknown'),
            (20, 36, 'doubleSentinel'), (36, 38, 'zeroWordUnknown'),
        ):
            add(sha, i, h+a, h+z, 'topologyReference.'+name, exp)

    for sha, i, code, a, z, rows in checked(265):
        lists[sha, i].append((a-2, z))
        add(sha, i, a-2, a, 'externalEdgeList.count', 265)
        p0 = a
        for a, y, p, q, r, z1, h, s, t, m, end, tags, sub in rows:
            assert a == p0 and q == p+2 and z1 == r+1
            for x, v, name in (
                (a, y, 'externalClassTag'), (y, p, 'componentClassTag'),
                (p, q, 'componentInnerTag'), (q, r, 'componentBodyUnknown'),
                (r, z1, 'componentByteUnknown'), (z1, h, 'edgeReferenceTag'),
            ):
                add(sha, i, x, v, 'externalEdgeList.'+name, 265)
            prefix(sha, i, h, s, 265)
            assert len(sub) == 4
            for k, (j, _) in enumerate(sub):
                assert j == s+20*k
                for x, v, name in (
                    (0, 2, 'namingFirstTag'), (2, 4, 'namingWordUnknown'),
                    (4, 6, 'namingSecondTag'), (6, 8, 'namingFlagsUnknown'),
                    (8, 12, 'namingFeatureId'), (12, 16, 'namingCreationSecond'),
                    (16, 20, 'namingTailUnknown'),
                ):
                    add(sha, i, j+x, j+v, 'externalEdgeList.'+name, 265)
            assert t == s+80 and end == m+28
            for x, v, name in (
                (t, m, 'namingSuffixUnknown'), (m, m+8, 'signedSentinels'),
                (m+8, m+12, 'zeroWordUnknown'), (m+12, m+16, 'saveCode'),
                (m+16, end, 'zeroTailUnknown'),
            ):
                add(sha, i, x, v, 'externalEdgeList.'+name, 265)
            p0 = end
        assert p0 == z

    for sha, i, code, _, a, z, q, kind in checked(264):
        if not within(sha, i, a, q, 'literalReferenceInsideCountedList'):
            add(sha, i, a, z, 'topologyReference.declaration', 264)
            prefix(sha, i, z, q, 264)

    for sha, i, code, _, a, p, q, r, z, pp, kind, tag, *_ in compressed(
            264, 'component-ranges', 'component-counts'):
        if not within(sha, i, a, z, 'literalComponentInsideCountedList'):
            assert (sha, i, q, r) not in components
            components.add((sha, i, q, r))
            for x, v, name in (
                (a, p, 'declaration'), (p, q, 'innerTag'), (q, r, 'bodyUnknown'),
                (r, z, 'tailByteUnknown'),
            ):
                add(sha, i, x, v, 'topologyComponent.'+name, 264)

    for sha, i, code, tag, a, r, z, h, end, kind, ref, comp, role in compressed(
            266, xz=True):
        if within(sha, i, tag, end, 'shortCandidateInsideCountedList'):
            continue
        if (sha, i, a, r) not in components:
            for x, v, name in (
                (tag, a, 'innerTag'), (a, r, 'bodyUnknown'),
                (r, z, 'tailByteUnknown'),
            ):
                add(sha, i, x, v, 'topologyComponent.'+name, 266)
        else:
            overlap['shortCandidateWithDeclaredComponent'] += 1
        add(sha, i, z, h, 'topologyReference.shortTag', 266)
        prefix(sha, i, h, end, 266)
    for spans in out.values():
        spans.sort()
        assert all(x[1] <= y[0] for x, y in zip(spans, spans[1:])), [
            (x, y) for x, y in zip(spans, spans[1:]) if x[1] > y[0]][:8]
    return out, overlap

def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263)]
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
