"""Assign the copied circle fields checked against source and native geometry."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE = Path(__file__).resolve().parent.parent


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def request(original, native):
    proof = {(r['file'], r['stream'], r['at']): r for r in load(native)['rows']}
    wanted = defaultdict(set)
    for r in load(original)['rows']:
        if r['position'] != 'center' or r['diagonalResidualMetres'] > 1e-9 or r['closureMetres'] > 1e-9:
            continue
        a, z = r['at'], r['end']
        assert z-a in (94, 100) and r['code'] == 16000
        key = r['file'][:8], r['stream'], None
        n = proof.pop((key[0], key[1], a))
        assert (n['code'], n['owner'], n['slot'], n['end']) == (r['code'], r['owner'], r['arc'], z)
        assert sum(len(q['circles']) for q in n['groups'] if q['group'] is None) == 1
        for x, y, name in (
            (0, 4, 'sketchP'), (4, 16, 'prefixZeroBytesUnknown'), (16, 20, 'matchingReleaseWord'),
            (20, 24, 'zeroWordUnknown'), (24, 26, 'markerOne'), (26, 28, 'envelopeShortTag'),
            (28, 32, 'centerMarkerOne'), (32, 56, 'centerWorldMetres'),
            (56, 64, 'fullCircleDiagonalMetres'), (64, 68, 'tailMarkerOne'), (68, z-a, 'tailUnknown')
        ):
            wanted[key].add((a+x, a+y, 'copiedCircle.'+name, 1227, ('outside',)))
    assert not proof
    return wanted


def main(original, native, dest):
    wanted = request(original, native)
    ledger = {(d, i): v for d, i, v in read(186, 'ledger') if (d, i, None) in wanted}
    prior = [{(d, i, j): v for d, i, j, v in checked(n, 'delta') if (d, i, j) in wanted}
             for n in ATLAS_DELTAS if n != 1227]
    counts = json.loads((BASE/'EXP1226'/'counts.json').read_text())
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
