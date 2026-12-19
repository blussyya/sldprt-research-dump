"""Map compound headers and independently checked fillet child keys."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1150'/'coverage.py')
prior_atlas = module_from_spec(spec)
spec.loader.exec_module(prior_atlas)
from extend import checked, merge, plan, read, write


def verified(q):
    return (bool(q['tests'][2]) and all(t['nativeType'] == 72 for t in q['tests'][2])
            and not any(q['tests'][j] for j in (0, 1, 3, 4)))


def spans(q, children):
    p = q['children'][0][0] - 14
    yield q['parent'], p, 'literalCompoundClass'
    for at, body, key in [(p, p, None), *[(x['at'], x['body'], x['keyAt']) for x in children]]:
        if at < body:
            label = 'literalFilletClass' if body-at > 2 else 'shortFilletTagUnknown'
            yield at, body, label
        yield body, body+2, 'contextReference'
        yield body+2, body+4, 'featureLinkTagUnknown'
        yield body+4, body+6, 'documentReference'
        yield body+6, body+10, 'namedFeatureOwner'
        yield body+10, body+14, 'nativeNameStamp'
        if key is not None:
            assert key == body+14
            yield key, key+4, 'nativeFilletKey'
    p = q['countAt']
    yield p, p+2, 'followingEdgeCount'


def main(output, scope):
    e = json.loads(lzma.decompress(scope.read_bytes()))
    backed = defaultdict(list)
    for q in e['native']['rows']:
        if verified(q):
            backed[q['file'], q['stream'], q['parent']].append(q)
    wanted = defaultdict(set)
    for q in e['groups']:
        if not (children := backed.pop((q['file'], q['stream'], q['parent']), [])):
            continue
        for a, z, label in spans(q, children):
            wanted[q['file'][:8], q['stream'], None].add((a, z, 'compoundFilletName.' + label))
    assert not backed
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if (d, i, j) in wanted}
             for n in prior_atlas.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if (d, i, None) in wanted}
    counts = json.loads((BASE/'EXP1150'/'counts.json').read_text())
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
            terms = [(a, z, label, 1151, ('outside',) if prior_atlas.labelled_unknown(label) else allowed)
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
    counts.pop('verifiedInlineRecords')
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    counts['extractedExplicitUnknown'] += unknown
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
