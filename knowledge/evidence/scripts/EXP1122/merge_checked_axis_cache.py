"""Map each axis and only the mouth points that match the archived profile."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE / 'EXP1121' / 'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, report):
    data = json.loads(report.read_text())
    h = data['file'][:8]
    requests = defaultdict(set)
    for r in data['rows']:
        assert not any(a or b for a, b in r['shifted'])
        key = h, r['stream'], None
        a = r['at']
        assert r['end'] == a+48 and r['axisError'] <= 1e-10
        requests[key].add((a+24, a+48, 'legacyRevolve.cacheAxisDirection', 1122, ('outside',)))
        if r['mouthError'] <= 1e-9:
            requests[key].add((a, a+24, 'legacyRevolve.cacheMatchingMouthMetres', 1122, ('outside',)))
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if j is None and d == h}
             for n in A.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if d == h}
    counts = json.loads((BASE / 'EXP1121' / 'counts.json').read_text())
    _, _, _, _, streams = read(186, 'atlas')[data['file']]
    added = Counter()
    conflicts = defaultdict(Counter)
    output = []
    for key, requests in sorted(requests.items()):
        d, i, _ = key
        kind, n, _ = streams[i]
        assert kind == 'Config-N-ResolvedFeatures'
        rows = ledger[d, i]
        for layer in prior:
            if patch := layer.get(key):
                rows = merge(rows, patch, n)
        ranges = plan(rows, requests, conflicts)
        assert all(old == 'outside' for _, _, _, _, old in ranges)
        output.append([*key, ranges])
        for a, z, label, _, _ in ranges:
            added[label] += z-a
    assert not conflicts and sum(added.values()) == 7080
    counts.update(newExtractedBytes=sum(added.values()), refinedExtractedBytes=0, byLabel=added,
                  refinedByLabel={}, byStream={'Config-N-ResolvedFeatures': sum(added.values())}, conflicts={}, deltaSHA256=write(delta, output))
    counts['remainingBytes']['extracted'] -= sum(added.values())
    counts['remainingResolvedFeatures'] -= sum(added.values())
    print(json.dumps(counts, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
