"""Map compound edge names that select one earlier native edge."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1151'/'coverage.py')
prior_atlas = module_from_spec(spec)
spec.loader.exec_module(prior_atlas)
from extend import checked, merge, plan, read, write


def witnesses(e):
    v = defaultdict(lambda: defaultdict(set))
    for q in e['native']:
        for w in q['witnesses']:
            for x in w['checks']:
                a = v[q['file'], q['stream'], x['at']]
                a['exact'].update((w['atom'], t['edge']) for t in x['complete'])
                for k in ('swappedFins', 'swappedEndpoints', 'shiftedKeys'):
                    a[k].update((w['atom'], t) for t in x[k])
    return v


def spans(q, proof):
    m, b = q['at'], q['body']
    assert b+20 == m
    yield q['tagAt'], b, 'literalEdgeClass' if q['literalTag'] else 'shortEdgeTagUnknown'
    yield b, b+12, 'edgeKindHeader'
    yield b+12, m, 'edgeAuxiliaryUnknown'
    yield m, m+16, 'edgeMarker'
    yield m+16, m+18, 'firstNameSelectorUnknown'
    for j, (a, *_words) in enumerate(q['roleNames']):
        if j<2:
            role = 'fin' if proof['swappedFins'] else ('forwardFin' if j==0 else 'reverseFin')
        else:
            role = 'endpoint' if proof['swappedEndpoints'] else ('firstEndpoint' if j==2 else 'secondEndpoint')
        yield a+8, a+12, role + 'FeatureId'
        yield a+12, a+16, role + 'Stamp'
        yield a+16, a+20, role + 'Key'


def main(output, scope):
    e = json.loads(lzma.decompress(scope.read_bytes()))
    backed = witnesses(e)
    wanted = defaultdict(set)
    exact = 0
    for q in e['groups']:
        for r in q['rows']:
            p = backed.pop((q['file'], q['stream'], r['at']), None)
            if p is None or len(p['exact']) != 1 or p['shiftedKeys']:
                continue
            exact += 1
            for a, z, label in spans(r, p):
                wanted[q['file'][:8], q['stream'], None].add((a, z, 'compoundEdgeName.' + label))
    assert not backed and exact == 231
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if (d, i, j) in wanted}
             for n in prior_atlas.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if (d, i, None) in wanted}
    counts = json.loads((BASE/'EXP1151'/'counts.json').read_text())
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
            terms = [(a, z, label, 1152, ('outside',) if prior_atlas.labelled_unknown(label) else allowed)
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
    counts['verifiedCompoundEdges'] = exact
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    counts['extractedExplicitUnknown'] += unknown
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
