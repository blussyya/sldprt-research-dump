"""Add new original line copies; keep the scalar exception unassigned."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE / 'EXP1124' / 'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, source):
    rows = json.loads(source.read_text())['rows']
    assert len(rows) == 14
    older = json.loads((BASE / 'EXP1124' / 'checked-axis-line-ends.json').read_text())['rows']
    assigned = {(r['file'], r['stream'], r['at']) for r in older}
    requests = defaultdict(set)
    for r in rows:
        a = r['at']
        key = r['file'][:8], r['stream'], None
        if (r['file'], r['stream'], a) in assigned:
            continue
        err, _ = r['ends']
        if err[1] > 1e-9 or err[2] > 1e-10:
            continue
        assert not any(r['shifted'])
        fields = [(8, 32, 'axisFirstPointMetres'), (32, 56, 'axisDirection')]
        if err[0] <= 1e-9:
            fields.append((0, 8, 'axisLineLengthMetres'))
        for p, q, name in fields:
            requests[key].add((a+p, a+q, 'revolveLineCopy.'+name, 1125, ('outside',)))
    subset = {k[:2] for k in requests}
    prior = [{(d, i, j): rs for d, i, j, rs in checked(n, 'delta') if j is None and (d, i) in subset}
             for n in A.ATLAS_DELTAS]
    ledger = {(d, i): rs for d, i, rs in read(186, 'ledger') if (d, i) in subset}
    counts = json.loads((BASE / 'EXP1124' / 'counts.json').read_text())
    atlas = {h[:8]: v for h, v in read(186, 'atlas').items()}
    added, conflicts = Counter(), defaultdict(Counter)
    output = []
    for key, request in sorted(requests.items()):
        d, i, _ = key
        kind, n, _ = atlas[d][-1][i]
        assert kind == 'Config-N-ResolvedFeatures'
        rr = ledger[d, i]
        for layer in prior:
            if patch := layer.get(key):
                rr = merge(rr, patch, n)
        ranges = plan(rr, request, conflicts)
        output.append([*key, ranges])
        for a, z, label, _, old in ranges:
            assert old == 'outside'
            added[label] += z-a
    n = sum(added.values())
    assert not conflicts and n == 336
    counts.update(newExtractedBytes=n, refinedExtractedBytes=0, byLabel=added, refinedByLabel={},
                  byStream={'Config-N-ResolvedFeatures': n}, conflicts={}, deltaSHA256=write(delta, output))
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    print(json.dumps(counts, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
