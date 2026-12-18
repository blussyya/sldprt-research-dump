"""Apply checked OleItems ranges to the original extracted atlas."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B/'EXP200'))
from extend import checked, merge, plan, read, write
spec = spec_from_file_location('prior', B/'EXP1016'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
out, evidence = map(Path, sys.argv[1:])
W = {(r['file'][:8], r['stream'], None): r for r in json.loads(evidence.read_text())['rows']
     if r['scope'] == 'original'}
ledger = {(f, i): rows for f, i, rows in read(186, 'ledger')}
layers = [{(f, i, j): rows for f, i, j, rows in checked(n, 'delta') if j is None}
          for n in A.ATLAS_DELTAS]
add = Counter()
conflicts = defaultdict(Counter)
update = []
for sha, (_, _, _, _, streams) in read(186, 'atlas').items():
    for i, (family, size, _) in enumerate(streams):
        key = (sha[:8], i, None)
        if not (r := W.pop(key, None)):
            continue
        assert family == 'OleItems' and r['bytes'] == size
        prior = ledger[sha[:8], i]
        for layer in layers:
            if p := layer.get(key):
                prior = merge(prior, p, size)
        assert prior == [[0, size, 'outside']]
        wanted = [(a, z, 'oleItems.'+k, 1019, ('outside',)) for a, z, k in r['ranges']]
        patch = plan(prior, wanted, conflicts)
        assert sum(z-a for a, z, *_ in patch) == size
        for a, z, k, *_ in patch:
            add[k] += z-a
        update.append([*key, patch])
assert not W and not conflicts
summary = json.loads((B/'EXP1016'/'counts.json').read_text())
total = sum(add.values())
assert total == 261127
summary.update(newExtractedBytes=total, remainingOleItems=0, byLabel=add, refinedByLabel={},
               conflicts=conflicts, deltaSHA256=write(out, sorted(update)))
summary['remainingBytes']['extracted'] -= total
summary['extractedExplicitUnknown'] += sum(v for k,v in add.items() if A.labelled_unknown(k))
print(json.dumps(summary, sort_keys=True, indent=2))
