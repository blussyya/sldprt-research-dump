"""Map the tested length and line-copy fields in the original extracts."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE / 'EXP1123' / 'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, legacy, named):
    heights = json.loads(legacy.read_text())
    frames = json.loads(named.read_text())
    wanted = defaultdict(set)
    for r in heights['rows']:
        if r['residualMetres'] > 1e-9:
            continue
        assert not any(r['shifted'])
        a = r['at']
        key = heights['file'][:8], r['stream'], None
        wanted[key].add((a, a+8, 'legacyRevolve.cacheMatchingSketchHeightMetres', 1124, ('outside',)))
    for r in frames['rows']:
        assert not any(r['shifted']) and not any(r['residuals'])
        a = r['at']
        assert r['end'] == a+56
        key = r['file'][:8], r['stream'], None
        for x, z, label in ((0, 8, 'axisLineLengthMetres'), (8, 32, 'axisFirstPointMetres'),
                            (32, 56, 'axisDirection')):
            wanted[key].add((a+x, a+z, 'revolveLineCopy.'+label, 1124, ('outside',)))
    subset = {k[:2] for k in wanted}
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if j is None and (d, i) in subset}
             for n in A.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if (d, i) in subset}
    counts = json.loads((BASE / 'EXP1123' / 'counts.json').read_text())
    atlas = {h[:8]: v for h, v in read(186, 'atlas').items()}
    added, conflicts = Counter(), defaultdict(Counter)
    output = []
    for key, request in sorted(wanted.items()):
        d, i, _ = key
        kind, n, _ = atlas[d][-1][i]
        assert kind == 'Config-N-ResolvedFeatures'
        rows = ledger[d, i]
        for layer in prior:
            if patch := layer.get(key):
                rows = merge(rows, patch, n)
        ranges = plan(rows, request, conflicts)
        output.append([*key, ranges])
        for a, z, label, _, old in ranges:
            assert old == 'outside'
            added[label] += z-a
    changes = sum(added.values())
    assert not conflicts and changes == 1448
    counts.update(newExtractedBytes=changes, refinedExtractedBytes=0, byLabel=added, refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures': changes}, conflicts={}, deltaSHA256=write(delta, output))
    counts['remainingBytes']['extracted'] -= changes
    counts['remainingResolvedFeatures'] -= changes
    print(json.dumps(counts, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
