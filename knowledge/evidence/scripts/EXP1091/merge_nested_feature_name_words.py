"""Add checked shell and curve-pattern name words without changing earlier labels."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1081'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, name_reports):
    rows = json.loads(lzma.decompress(name_reports.read_bytes()))['rows']
    patches = defaultdict(set)
    for r in rows:
        if r['matchedStates'] == 0:
            continue
        start = r['start']
        roles = {8:'outerFeatureId', 12:'outerSavedSecond', 24:'seedFeatureId',
                 28:'seedSavedSecond', 32:'seedKey'}
        family = 'shellFaceName'
        if r['family'] == 'CrvPattern':
            family = 'curvePatternFaceName'
            roles[44] = 'copyOrdinal'
        assert r['family'] in ('Shell','CrvPattern')
        for offset,role in roles.items():
            name = family + '.' + role
            patches[r['file'][:8], r['stream'], None].add((start+offset,start+offset+4,name,1091,('outside',)))
    prev = [{(d,i,j):vals for d,i,j,vals in checked(n,'delta') if j is None} for n in A.ATLAS_DELTAS]
    ledger = {(d,i):ranges for d,i,ranges in read(186,'ledger')}
    conflicts = defaultdict(Counter)
    added = Counter()
    output = []
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(family,size,_) in enumerate(streams):
            key = h[:8],i,None
            if not (request := patches.pop(key,None)):
                continue
            assert family == 'Config-N-ResolvedFeatures'
            bounds = ledger[key[:2]]
            for p in prev:
                if chunk := p.get(key):
                    bounds = merge(bounds,chunk,size)
            selected = plan(bounds,request,conflicts)
            if selected:
                output.append([*key,selected])
                for start,stop,label,_,before in selected:
                    assert before == 'outside'
                    added[label] += stop-start
    assert not patches
    counts = json.loads((BASE/'EXP1081'/'counts.json').read_text())
    size = sum(added.values())
    counts.update(newExtractedBytes=size, byLabel=added, conflicts=conflicts,
                  deltaSHA256=write(delta, sorted(output)))
    counts['remainingBytes']['extracted'] -= size
    counts['remainingResolvedFeatures'] -= size
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
