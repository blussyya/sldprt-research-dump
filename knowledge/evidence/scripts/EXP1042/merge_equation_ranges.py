"""Add checked equation strings and counts to the original atlas."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('prior', BASE / 'EXP1038' / 'coverage.py')
prior = module_from_spec(spec)
spec.loader.exec_module(prior)
from extend import checked, merge, plan, read, write


def ranges(headers, tokens):
    selections = defaultdict(set)
    for r in json.loads(headers.read_bytes())['original']['rows']:
        l, le = r['firstText']
        r2, re = r['secondText']
        a, s, z = r['operator']
        p = r['countAt']
        assert le + 16 == r2 and re + 12 == p and p + 2 == a
        key = (r['file'][:8], r['stream'], None)
        for x, y, label in (
            (l, le, 'quotedLeftText'),
            (le, le + 8, 'leftWordsUnknown'),
            (le + 8, le + 12, 'quotedLeftCodeUnitCount'),
            (le + 12, r2, 'leftOperandKind'),
            (r2, re, 'copiedQuotedLeftText'),
            (re, p, 'rightWordsUnknown'),
            (p, p + 2, 'rightTokenCount'),
            (a, s, 'operatorClass'),
            (s, z, 'equalsText'),
        ):
            selections[key].add((x, y, 'equation.' + label, 1042, ('outside',)))
    for h, _, i, _, spans in json.loads(tokens.read_bytes())['original']['ranges']:
        key = (h[:8], i, None)
        for span in spans:
            a, a2 = span[:2]
            assert a2 == a + 16
            selections[key].add((a, a2, 'equation.tokenFollowUnknown', 1042, ('outside',)))
            if len(span) == 4:
                b, label = span[2:]
                assert label == 'sideCopy'
                selections[key].add((a2, b, 'equation.rightSideCopy', 1042, ('outside',)))
            else:
                s, z, kind, _ = span[2:]
                for x, y, label in ((a2, s, kind + 'Class'), (s, z, kind + 'Text')):
                    selections[key].add((x, y, 'equation.' + label, 1042, ('outside',)))
    return selections


def main(dest, headers, tokens):
    selections = ranges(headers, tokens)
    ledger = {(h, i): v for h, i, v in read(186, 'ledger')}
    deltas = [{(h, i, j): v for h, i, j, v in checked(n, 'delta') if j is None}
              for n in prior.ATLAS_DELTAS]
    add = Counter()
    conflicts = defaultdict(Counter)
    update = []
    for h, (_, _, _, _, streams) in read(186, 'atlas').items():
        for i, (family, size, _) in enumerate(streams):
            key = (h[:8], i, None)
            if not (selection := selections.pop(key, None)):
                continue
            assert family == 'Config-N'
            rows = ledger[h[:8], i]
            for delta in deltas:
                if p := delta.get(key):
                    rows = merge(rows, p, size)
            patch = plan(rows, selection, conflicts)
            for a, z, label, *_ in patch:
                add[label] += z - a
            if patch:
                update.append([*key, patch])
    assert not selections
    totals = json.loads((BASE / 'EXP1038' / 'counts.json').read_text())
    added = sum(add.values())
    totals.update(newExtractedBytes=added, byLabel=add, refinedByLabel={}, conflicts=conflicts,
                  deltaSHA256=write(dest, sorted(update)))
    totals['remainingBytes']['extracted'] -= added
    totals['remainingConfigN'] -= added
    totals['extractedExplicitUnknown'] += sum(n for k, n in add.items() if prior.labelled_unknown(k))
    print(json.dumps(totals, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
