"""Map checked thread settings ranges without assigning native thread geometry."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('prior', BASE / 'EXP1042' / 'coverage.py')
prior = module_from_spec(spec)
spec.loader.exec_module(prior)
from extend import checked, merge, plan, read, write


def selects(path):
    requests = defaultdict(set)
    for r in json.loads(path.read_bytes())['original']['records']:
        if r['state'] != 'checked':
            continue
        key = (r['file'][:8], r['stream'], None)
        a = r['manager']
        p = a + 23
        q = r['headerAt']
        assert r['length'] + p == r['views']
        def add(x, y, label):
            assert 0 <= x <= y <= r['views']
            if x < y:
                requests[key].add((x, y, 'threadSettings.' + label, 1044, ('outside',)))

        add(a, p, 'managerDeclaration')
        add(p, p + q, 'zeroPrefixUnknown')
        add(p + q, p + q + 4, 'selector')
        add(p + q + 4, p + q + 8, 'slotCount')
        end = p + q + 8
        for s in r['slots']:
            a, z = s['start'] + p, s['end'] + p
            assert a == end and z > a
            add(a, a + 4, 'slotFlag')
            if not s.get('inactive', False):
                d, de = (x + p for x in s['firstDoubles'])
                x, y = (t + p for t in s['firstString'])
                y2, x2 = (t + p for t in s['secondString'])
                mat, me = (t + p for t in s['matrix'])
                assert y == y2 and me - mat == 72 and s['identity']
                add(a + 4, d, 'slotWordsUnknown')
                add(d, de, 'firstDoublesUnknown')
                add(de, x, 'betweenDoublesAndStringUnknown')
                add(x, y, 'firstCString')
                add(y, x2, 'secondCString')
                add(x2, mat, 'betweenStringAndMatrixUnknown')
                add(mat, me, 'identityMatrix')
                add(me, z, 'afterMatrixUnknown')
            end = z
        assert end == p + r['end']
        add(end, r['views'], 'afterListUnknown')
    return requests


def main(dest, source):
    requests = selects(source)
    ledger = {(d, i): r for d, i, r in read(186, 'ledger')}
    layers = [{(d, i, j): r for d, i, j, r in checked(n, 'delta') if j is None}
              for n in prior.ATLAS_DELTAS]
    add = Counter()
    conflicts = defaultdict(Counter)
    update = []
    for h, (_, _, _, _, streams) in read(186, 'atlas').items():
        for i, (family, size, _) in enumerate(streams):
            key = (h[:8], i, None)
            if not (request := requests.pop(key, None)):
                continue
            assert family == 'Config-N'
            r = ledger[h[:8], i]
            for layer in layers:
                if patch := layer.get(key):
                    r = merge(r, patch, size)
            patch = plan(r, request, conflicts)
            for a, z, label, *_ in patch:
                add[label] += z - a
            if patch:
                update.append([*key, patch])
    assert not requests
    totals = json.loads((BASE / 'EXP1042' / 'counts.json').read_text())
    n = sum(add.values())
    totals.update(newExtractedBytes=n, byLabel=add, refinedByLabel={}, conflicts=conflicts,
                  deltaSHA256=write(dest, sorted(update)))
    totals['remainingBytes']['extracted'] -= n
    totals['remainingConfigN'] -= n
    totals['extractedExplicitUnknown'] += sum(n for k, n in add.items() if prior.labelled_unknown(k))
    print(json.dumps(totals, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
