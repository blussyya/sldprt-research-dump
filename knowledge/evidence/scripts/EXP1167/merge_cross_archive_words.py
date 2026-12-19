"""Add the independently bounded word at the end of checked naming rows."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1166'/'coverage.py')
prior_atlas = module_from_spec(spec)
spec.loader.exec_module(prior_atlas)
from extend import checked, merge, plan, read, write


def main(output, scope):
    source = json.loads(lzma.decompress(scope.read_bytes()))
    wanted = defaultdict(set)
    expected = {}
    for d,i,code,k,p,status,native_type,faces in source:
        key = d,i,None
        expected[key] = k
        name = 'nativeFaceWord' if status == 'assigned' else 'terminalWordUnknown'
        wanted[key].add((p,p+4,'crossArchiveNaming.'+name))
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if (d, i, j) in wanted}
             for n in prior_atlas.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if (d, i, None) in wanted}
    counts = json.loads((BASE/'EXP1166'/'counts.json').read_text())
    adds, refs, conflicts, rows, families = Counter(), Counter(), defaultdict(Counter), [], Counter()
    unknown = 0
    for h, (_, _, _, _, streams) in read(186, 'atlas').items():
        for i, (kind, size, _) in enumerate(streams):
            key = h[:8], i, None
            if not (terms := wanted.pop(key, ())):
                continue
            assert kind == expected.pop(key)
            prior_spans = ledger.pop((h[:8], i))
            for d in prior:
                if replacement := d.pop(key, None):
                    prior_spans = merge(prior_spans, replacement, size)
            terms = [(a, z, label, 1167, ('outside',))
                     for a, z, label in terms]
            patches = plan(prior_spans, terms, conflicts)
            if patches:
                rows.append([*key, patches])
            for a, z, label, _, old in patches:
                if old != 'outside':
                    assert prior_atlas.labelled_unknown(old)
                (adds if old == 'outside' else refs)[label] += z-a
                families[kind] += (z-a)*(old=='outside')
                unknown += (z-a) * (prior_atlas.labelled_unknown(label)-prior_atlas.labelled_unknown(old))
    assert not wanted and not ledger and not expected and not any(prior)
    n, r = sum(adds.values()), sum(refs.values())
    counts.update(newExtractedBytes=n, refinedExtractedBytes=r, byLabel=adds, refinedByLabel=refs,
                  affectedStreams=len(rows), conflicts=conflicts, byStream=families,
                  deltaSHA256=write(output, sorted(rows)))
    counts['remainingBytes']['extracted'] -= n
    for key,family in (('remainingCMgr','CMgr'),('remainingConfigN','Config-N'),
                       ('remainingVisualStates','VisualStates')):
        counts[key] -= families[family]
    counts['extractedExplicitUnknown'] += unknown
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
