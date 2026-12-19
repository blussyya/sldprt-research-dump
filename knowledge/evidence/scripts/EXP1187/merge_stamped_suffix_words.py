"""Map exact copied suffix words inside current original atlas gaps."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1180'/'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
from extend import checked, merge, plan, read, write


def main(output, proof):
    source = json.loads(proof.read_text())['rows']
    wanted = defaultdict(set)
    by_type = Counter()
    for row in source:
        if row['typeAlt'] or row['shiftAlt']:
            continue
        (code, width), = {(h[0],len(h[4])) for h in row['center']}
        p = row['keyAt']
        assert 4*width <= row['room']
        key = row['file'],row['stream'],None
        by_type[code] += 1
        for j in range(width):
            label = 'checkedCopiedName.'+f'type{code}Word{5+j}'
            wanted[key].add((p+4*j,p+4*j+4,label,1187,('outside',)))
    ledger = {(d,i):v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if (d,i,j) in wanted}
             for n in atlas.ATLAS_DELTAS]
    conflicts = defaultdict(Counter)
    adds = Counter()
    changed = []
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h = digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key = h,i,None
            terms = wanted.pop(key,())
            if not terms:
                continue
            assert kind == 'Config-N-ResolvedFeatures'
            spans = ledger.pop((h,i))
            for layer in prior:
                if patch := layer.pop(key,None):
                    spans = merge(spans,patch,size)
            patches = plan(spans,terms,conflicts)
            if patches:
                changed.append([*key,patches])
            for a,z,label,_,old in patches:
                assert old == 'outside' and not atlas.labelled_unknown(label)
                adds[label] += z-a
    assert not wanted and not ledger and not any(prior)
    count = json.loads((BASE/'EXP1180'/'counts.json').read_text())
    n = sum(adds.values())
    assert n == sum((4 if t==78 else 8)*c for t,c in by_type.items())
    count.update(newExtractedBytes=n,refinedExtractedBytes=0,byLabel=adds,refinedByLabel={},
                 affectedStreams=len(changed),conflicts=conflicts,
                 checkedRareCopiedNames=by_type,byStream={'Config-N-ResolvedFeatures':n},
                 deltaSHA256=write(output,sorted(changed)))
    count['remainingBytes']['extracted'] -= n
    count['remainingResolvedFeatures'] -= n
    print(json.dumps(count,indent=1,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
