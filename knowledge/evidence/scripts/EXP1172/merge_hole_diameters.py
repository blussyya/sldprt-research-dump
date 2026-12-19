"""Place the source f64 values independently verified on native hole supports."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1171'/'coverage.py')
prior_atlas = module_from_spec(spec)
spec.loader.exec_module(prior_atlas)
from extend import checked, merge, plan, read, write


def main(output, scope):
    source = json.loads(lzma.decompress(scope.read_bytes()))
    wanted = defaultdict(set)
    roles = dict(through='throughDiameterMetres',tapDrill='tapDrillDiameterMetres',
                 counterbore='counterboreDiameterMetres',nearCountersinkDiameter='nearCountersinkDiameterMetres',
                 nearCountersinkAngle='nearCountersinkIncludedAngleRadians')
    for d,i,code,owner,at,kind,role,child,name,p,value,observed,agrees,face in source['rows']:
        if agrees:
            wanted[d,i,None].add((p,p+8,'checkedHoleDimension.'+roles[role]))
    prior = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if (d, i, j) in wanted}
             for n in prior_atlas.ATLAS_DELTAS]
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger') if (d, i, None) in wanted}
    counts = json.loads((BASE/'EXP1171'/'counts.json').read_text())
    adds, refs, conflicts, rows, families = Counter(), Counter(), defaultdict(Counter), [], Counter()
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
            terms = [(a, z, label, 1172, ('outside',))
                     for a, z, label in terms]
            patches = plan(prior_spans, terms, conflicts)
            if patches:
                rows.append([*key, patches])
            for a, z, label, _, old in patches:
                assert old == 'outside'
                (adds if old == 'outside' else refs)[label] += z-a
                families[kind] += (z-a)*(old=='outside')
                unknown += (z-a) * (prior_atlas.labelled_unknown(label)-prior_atlas.labelled_unknown(old))
    assert not wanted and not ledger and not any(prior)
    n, r = sum(adds.values()), sum(refs.values())
    counts.update(newExtractedBytes=n, refinedExtractedBytes=r, byLabel=adds, refinedByLabel=refs,
                  affectedStreams=len(rows), conflicts=conflicts, byStream=families,
                  deltaSHA256=write(output, sorted(rows)))
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    counts['extractedExplicitUnknown'] += unknown
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
