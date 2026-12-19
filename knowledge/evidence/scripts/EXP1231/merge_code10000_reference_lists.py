"""Place the code-10000 records and independently checked native body words."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE = Path(__file__).resolve().parent.parent


def request(original,native):
    wanted = defaultdict(set)
    proof = json.loads(lzma.decompress(original.read_bytes()))
    checkedNative={(r['file'],r['stream'],r['at']):r for r in json.loads(lzma.decompress(native.read_bytes()))['rows']}
    for row in proof['rows']:
        a, p, z, code = (row[k] for k in ('at', 'body', 'end', 'code'))
        assert row['shifted'] == row['shiftedStart'] == 0 and code == 10000
        key = row['file'][:8], row['stream'], None
        group = wanted[key]
        n=checkedNative.pop((key[0],key[1],a))
        owner=row['owner']
        assert n['feature']==owner and n['atoms']+[n['third']]==row['bodyWords']

        def mark(q, e, name):
            assert a <= q <= e <= z
            if q < e:
                group.add((q, e, 'featureReferencePrelude.'+name, 1231, ('outside',)))

        mark(a, a+6, 'zeroPrefixUnknown')
        q = a+6
        for letter, records in zip(('A', 'B'), row['lists']):
            mark(q, q+4, 'list'+letter+'Count')
            q += 4
            for _, _ in records:
                mark(q, q+2, 'list'+letter+'FirstWordUnknown')
                mark(q+2, q+4, 'list'+letter+'SecondWordUnknown')
                q += 4
        assert q+2 == p
        mark(q, p, 'twoZeroBytesUnknown')
        for x, y, name in (
            (0, 4, 'bodyOneMarker'), (4, 8, 'bodyFirstWordUnknown'), (8, 12, 'bodyModeUnknown'),
            (12, 16, 'bodySecondOneMarker'), (16, 18, 'bodyVariantUnknown'),
            (18, 20, 'bodyFirstClassTag'), (20, 22, 'bodySecondClassTag'), (22, 24, 'bodyTwoMarker'),
            (24, 29, 'bodyZeroBytesUnknown'), (29, 33, 'bodySecondWordUnknown'),
            (33, 37, 'bodyThirdWordUnknown'), (37, 65, 'bodyFirstZeroRunUnknown')
        ):
            mark(p+x, p+y, name)
        if n['modifiers'][0] and not n['modifiers'][1] and any(g is not None and any(
                face[4] is not None and face[4]!=owner for face in ids) for _,g,_,ids,_ in n['matching']):
            assert (p+4,p+8,'featureReferencePrelude.bodyFirstWordUnknown',1231,('outside',)) in group
            for start,label in ((4,'currentFeatureResultAtomId'),(29,'priorBodyAtomId'),(33,'duplicatePriorBodyAtomId')):
                if start==33 and n['atoms'][1]!=n['third']:continue
                candidate=next(v for v in group if v[:2]==(p+start,p+start+4))
                group.remove(candidate)
                mark(p+start,p+start+4,label)
        if code >= 11000:
            mark(p+65, p+81, 'allOnesRun')
            stop = z-4 if code >= 17000 else z
            mark(p+81, stop, 'bodyLastZeroRunUnknown')
            mark(stop, z, 'matchingReleaseWord')
        else:
            assert p+65 == z and row['release'] == 0
    assert not checkedNative
    return wanted


def main(original,native,dest):
    wanted = request(original,native)
    ledger = {(d, i): v for d, i, v in read(186, 'ledger') if (d, i, None) in wanted}
    prior = [{(d, i, j): v for d, i, j, v in checked(n, 'delta') if (d, i, j) in wanted}
             for n in ATLAS_DELTAS if n != 1231]
    counts = json.loads((BASE/'EXP1230'/'counts.json').read_text())
    adds, differences = Counter(), defaultdict(Counter)
    out = []
    for h, (_, _, _, _, streams) in read(186, 'atlas').items():
        d = h[:8]
        for i, (kind, length, _) in enumerate(streams):
            key = d, i, None
            terms = wanted.pop(key, None)
            if not terms:
                continue
            assert kind == 'Config-N-ResolvedFeatures'
            cur = ledger.pop((d, i))
            for layer in prior:
                if patch := layer.pop(key, None):
                    cur = merge(cur, patch, length)
            changes = plan(cur, sorted(terms), differences)
            if changes:
                out.append([*key, changes])
            for a, z, name, _, old in changes:
                assert old == 'outside'
                adds[name] += z-a
    assert not wanted and not ledger and not any(prior)
    n = sum(adds.values())
    u = sum(v for name, v in adds.items() if labelled_unknown(name))
    counts.update(newExtractedBytes=n, refinedExtractedBytes=0, explicitUnknownChange=u,
                  byLabel=adds, refinedByLabel={}, affectedStreams=len(out), conflicts=differences,
                  deltaSHA256=write(dest, sorted(out)))
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    counts['extractedExplicitUnknown'] += u
    print(json.dumps(counts, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
