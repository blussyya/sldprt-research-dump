"""Map the diagonalized moments and frame without assigning intervening words."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE / 'EXP1122' / 'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, report):
    data = json.loads(report.read_text())
    wanted = {(r['file'][:8], r['stream'], None): r for r in data['rows']}
    assert len(wanted) == 3
    subset = {k[:2] for k in wanted}
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if j is None and (d, i) in subset}
             for n in A.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if (d, i) in subset}
    counts = json.loads((BASE / 'EXP1122' / 'counts.json').read_text())
    atlas = read(186, 'atlas')
    added, refined, conflicts = Counter(), Counter(), defaultdict(Counter)
    output = []
    allow = ('outside', 'massRecord.copiedFieldsUnknown')
    for key, r in sorted(wanted.items()):
        d, i, _ = key
        kind, n, _ = atlas[r['file']][-1][i]
        assert kind == 'CMgr'
        a = r['at']
        assert r['rotatedRelative'] <= 1e-12 and not any(r['shifted'])
        assert r['identityRelative'] > 1e-12 and r['transposedRelative'] > 1e-12
        requests = [(a+152, a+176, 'massRecord.principalMoments', 1123, allow),
                    (a+176, a+248, 'massRecord.principalAxisRows', 1123, allow)]
        rows = ledger[d, i]
        for layer in prior:
            if patch := layer.get(key):
                rows = merge(rows, patch, n)
        ranges = plan(rows, requests, conflicts)
        output.append([*key, ranges])
        for a, z, label, _, old in ranges:
            (added if old == 'outside' else refined)[label] += z-a
    assert not conflicts and sum(added.values())+sum(refined.values()) == 288
    new, ref = sum(added.values()), sum(refined.values())
    counts.update(newExtractedBytes=new, refinedExtractedBytes=ref, byLabel=added, refinedByLabel=refined,
                  byStream={'CMgr': new}, conflicts={}, deltaSHA256=write(delta, output))
    counts['remainingBytes']['extracted'] -= new
    counts['remainingCMgr'] -= new
    counts['extractedExplicitUnknown'] -= ref
    print(json.dumps(counts, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
