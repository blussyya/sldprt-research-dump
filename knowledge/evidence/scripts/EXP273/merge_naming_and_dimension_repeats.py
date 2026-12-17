"""EXP-273. Mark checked naming rows and repeated annotation ranges."""
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)
    naming = set()
    overlap = Counter()

    def add(sha, i, a, z, name, exp, allowed=('outside',)):
        assert a <= z
        if a < z:
            out[sha[:8], i, None].append([a, z, name, exp, allowed])

    for sha, i, _, h, _, rows in checked(268):
        for j, (a, _) in enumerate(rows):
            assert a >= h+38 and (a-h-38)%20 == 0
            assert (sha, i, a) not in naming
            naming.add((sha, i, a))
            for x, z, name in (
                (0, 2, 'firstClassTag'), (2, 4, 'wordUnknown'), (4, 6, 'secondClassTag'),
                (6, 8, 'linkUnknown'), (8, 12, 'featureId'), (12, 16, 'nodeSecond'),
            ):
                add(sha, i, a+x, a+z, 'topologyNaming.'+name, 268)

    p = BASE/'EXP269'
    body = gzip.decompress((p/'ranges.json.gz').read_bytes())
    assert hashlib.sha256(body).hexdigest() == json.loads(
        (p/'counts.json').read_text())['rangesSHA256']
    for sha, i, a, z, kind in json.loads(body)['fields']:
        assert z-a == 4 and (sha, i, a-16) in naming
        if kind == 'commonOrdinal':
            add(sha, i, a, z, 'topologyNaming.rootWordUnknown', 269)
        else:
            assert kind in ('externalEdgeOrdinal', 'externalFaceOrdinal')
            add(sha, i, a, z, 'topologyNaming.'+kind, 269,
                ('outside', 'externalEdgeList.namingTailUnknown'))

    for sha, i, code, p, a, c, v, t, h, s, _, _ in checked(271):
        assert a == p+2 and c+4 <= v <= t and h == t+2
        assert len(s) == 5 and h < s[0]
        for x, z, name in (
            (p, a, 'shortTag'), (a, c, 'settingsUnknown'), (c, c+4, 'viewCount'),
            (c+4, v, 'viewIds'), (v, t, 'settingsTailUnknown'), (t, h, 'handleTag'),
            (h, s[0], 'handleFieldsUnknown'),
        ):
            add(sha, i, x, z, 'displayedDimensionRepeat.'+name, 271)
        for x, z in zip(s, s[1:]):
            add(sha, i, x, z, 'displayedDimensionRepeat.annotationString', 271)

    # Prefer the field with a checked topology ID and archive time if ranges intersect.
    for key, spans in out.items():
        clean = []
        end = 0
        for r in sorted(spans):
            if r[0] < end:
                assert r[3] == 271
                overlap['annotationAgainstNaming'] += min(r[1], end)-r[0]
            if r[1] > end:
                clean.append([max(r[0], end), *r[1:]])
                end = r[1]
        out[key] = clean
    return out, overlap

def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267)]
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
