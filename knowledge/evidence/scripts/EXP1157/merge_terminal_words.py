"""Map exact terminal name words with no shifted aliases."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1152'/'coverage.py')
prior_atlas = module_from_spec(spec)
spec.loader.exec_module(prior_atlas)
from extend import checked, merge, plan, read, write


def main(output, scope):
    source = json.loads(lzma.decompress(scope.read_bytes()))
    wanted = defaultdict(set)
    cases = set()
    for q in source:
        for w in q['witnesses']:
            for edge in w['checks']:
                if len(edge['complete']) != 1:
                    continue
                for r in edge['suffix']:
                    if not r['exact'] or any(r['shifted']) or len(r['types']) != 1:
                        continue
                    m, = r['match']
                    assert m['type'] == r['types'][0]
                    key = q['file'][:8], q['stream'], None
                    for j, _ in enumerate(m['v']):
                        a = r['at'] + 20 + j*4
                        wanted[key].add((a, a+4, 'terminalEdgeName.nativeWord'+str(6+j)))
                    cases.add((*key, r['at']))
    assert len(cases) == 121
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if (d, i, j) in wanted}
             for n in prior_atlas.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if (d, i, None) in wanted}
    counts = json.loads((BASE/'EXP1152'/'counts.json').read_text())
    adds, refs, conflicts, rows = Counter(), Counter(), defaultdict(Counter), []
    unknown = 0
    for h, (_, _, _, _, streams) in read(186, 'atlas').items():
        for i, (kind, size, _) in enumerate(streams):
            key = h[:8], i, None
            if not (terms := wanted.pop(key, ())):
                continue
            assert kind == 'Config-N-ResolvedFeatures'
            prior_spans = ledger.pop((h[:8], i))
            for d in prior:
                if replacement := d.pop(key, None):
                    prior_spans = merge(prior_spans, replacement, size)
            allowed = tuple({'outside', *(k for _, _, k, *_ in prior_spans if prior_atlas.labelled_unknown(k))})
            terms = [(a, z, label, 1157, ('outside',) if prior_atlas.labelled_unknown(label) else allowed)
                     for a, z, label in terms]
            patches = plan(prior_spans, terms, conflicts)
            if patches:
                rows.append([*key, patches])
            for a, z, label, _, old in patches:
                if old != 'outside':
                    assert prior_atlas.labelled_unknown(old)
                (adds if old == 'outside' else refs)[label] += z-a
                unknown += (z-a) * (prior_atlas.labelled_unknown(label)-prior_atlas.labelled_unknown(old))
    assert not wanted and not ledger and not any(prior)
    n, r = sum(adds.values()), sum(refs.values())
    counts.update(newExtractedBytes=n, refinedExtractedBytes=r, byLabel=adds, refinedByLabel=refs,
                  affectedStreams=len(rows), conflicts=conflicts, byStream={'Config-N-ResolvedFeatures': n},
                  deltaSHA256=write(output, sorted(rows)))
    counts['verifiedTerminalNames'] = len(cases)
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    counts['extractedExplicitUnknown'] += unknown
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
