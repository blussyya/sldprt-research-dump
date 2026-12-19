"""Locate copied style bytes without replacing known fields."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE / 'EXP1126' / 'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, source):
    data = json.loads(lzma.decompress(source.read_bytes()))
    wanted = defaultdict(set)
    for T in data['templates']:
        assert T['codeCount'] >= 2 and T['examples']
        for d, i, c, j, a, b, controls in T['rows']:
            assert b-a == T['width'] and not any(controls)
            wanted[d[:8],i,None].add((a,b,'style.boundedTemplateVariantUnknown',1127,('outside',)))
    subset = {k[:2] for k in wanted}
    layers = [{(d, i, j): rr for d, i, j, rr in checked(n, 'delta') if j is None and (d, i) in subset}
              for n in A.ATLAS_DELTAS]
    ledger = {(d, i): rr for d, i, rr in read(186, 'ledger') if (d, i) in subset}
    counts = json.loads((BASE / 'EXP1126' / 'counts.json').read_text())
    atlas = {h[:8]: v for h, v in read(186, 'atlas').items()}
    added, overlaps = Counter(), defaultdict(Counter)
    output = []
    for key, requests in sorted(wanted.items()):
        d, i, _ = key
        kind, size, _ = atlas[d][-1][i]
        assert kind == 'Config-N'
        rr = ledger[d, i]
        for layer in layers:
            if patch := layer.get(key):
                rr = merge(rr, patch, size)
        selected = plan(rr, requests, overlaps)
        for a,z,label,_,old in selected:
            assert old == 'outside'
            added[label] += z-a
        if selected:
            output.append([*key,selected])
    n = sum(added.values())
    counts.update(newExtractedBytes=n, refinedExtractedBytes=0, byLabel=added, refinedByLabel={},
                  byStream={'Config-N':n}, conflicts=overlaps, deltaSHA256=write(delta, output),
                  affectedStreams=len(output),
                  comparedBytesBeforeAtlas=sum(b-a for rs in wanted.values() for a,b,*_ in rs))
    counts['remainingBytes']['extracted'] -= n
    counts['remainingConfigN'] -= n
    counts['extractedExplicitUnknown'] += n
    print(json.dumps(counts, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
