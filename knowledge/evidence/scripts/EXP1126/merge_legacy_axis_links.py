"""Map checked legacy wrappers, source IDs and the bounded unknown body."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE / 'EXP1125' / 'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, source):
    data = json.loads(source.read_text())
    assert data['counts']['sketchLine'] == 125 and data['counts']['referenceAxis'] == 25
    h = data['file'][:8]
    wanted = defaultdict(set)
    for r in data['rows']:
        d, p, t, z = r['fields']
        assert d+4 == p and p+45 == t and t+8 == z and not any(r['shifted'])
        ranges = [(d,p,'axisWrapperShortPair'),(p,p+2,'axisComponentTagCopy'),
                  (p+2,p+6,'axisComponentHeader2'),(p+6,t,'axisComponentBodyUnknown'),
                  (t,t+4,'axisSourceFeatureId'),(t+4,z,'axisSecondWordUnknown')]
        if 'lineKeyAt' in r:
            a = r['lineKeyAt']
            assert a == t+20
            ranges.append((a,a+4,'axisLineP'))
        else:
            a = r['cacheAt']
            assert a-t == 66
            ranges.append((a,a+8,'cacheAxisLengthMetres'))
            if not r['namedPointAndLength']:
                ranges.append((a+8,a+32,'cacheMismatchedAxisPointMetres'))
        for a, z, label in ranges:
            wanted[h,r['stream'],None].add((a,z,'legacyRevolve.'+label,1126,('outside',)))
    layers = [{(d, i, j): rr for d, i, j, rr in checked(n, 'delta') if j is None and d == h}
              for n in A.ATLAS_DELTAS]
    ledger = {(d, i): rr for d, i, rr in read(186, 'ledger') if d == h}
    counts = json.loads((BASE / 'EXP1125' / 'counts.json').read_text())
    atlas = read(186, 'atlas')[data['file']][-1]
    added, conflicts = Counter(), defaultdict(Counter)
    output = []
    for key, requests in sorted(wanted.items()):
        d, i, _ = key
        kind, size, _ = atlas[i]
        assert kind == 'Config-N-ResolvedFeatures'
        rr = ledger[d, i]
        for layer in layers:
            if patch := layer.get(key):
                rr = merge(rr, patch, size)
        spans = plan(rr, requests, conflicts)
        if spans:
            output.append([*key, spans])
        for a, z, label, _, old in spans:
            assert old == 'outside'
            added[label] += z-a
    n = sum(added.values())
    unknown = sum(v for k, v in added.items() if A.labelled_unknown(k))
    counts.update(newExtractedBytes=n, refinedExtractedBytes=0, byLabel=added, refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures': n}, conflicts=conflicts, deltaSHA256=write(delta, output))
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    counts['extractedExplicitUnknown'] += unknown
    print(json.dumps(counts, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
