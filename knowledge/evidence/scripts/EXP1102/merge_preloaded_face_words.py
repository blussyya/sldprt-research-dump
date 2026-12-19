"""Layer exact preloaded name words over gaps in the original atlas."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous', BASE/'EXP1091'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def primary_geometry(rows):
    keys = set()
    for r in rows:
        if r['sameSegment'] or len(r['primary']) != 1 or len(r['secondary']) != 1:
            continue
        for w in r['nativeMatches']:
            if w['surface'] != 'PLANE' or w['last'] != r['owner']:
                continue
            p, s = w['primary'][0], w['secondary'][0]
            if p and s and p[0] <= 1e-9 < s[0] and p[1] > 1e-9:
                keys.add((r['file'],r['stream'],r['at']))
    return keys


def main(delta, name_report, geometry_report):
    rows = json.loads(lzma.decompress(name_report.read_bytes()))['rows']
    geometry = primary_geometry(json.loads(lzma.decompress(geometry_report.read_bytes())))
    patches = defaultdict(set)
    for r in rows:
        if not r['matchedStates']:
            continue
        address = r['file'],r['stream'],r['at']
        side = r['family'] == 'moFromSktEnt3IntSurfIdRep_c'
        family = 'preloadedSideName' if side else 'preloadedCapName'
        roles = ('word5Unknown','word6Unknown','word7Unknown')
        if address in geometry:
            assert side
            geometry.remove(address)
            roles = ('primarySketchLineKey',*roles[1:])
        for i, role in enumerate(roles):
            a = r['at']+16+4*i
            patches[r['file'][:8],r['stream'],None].add((a,a+4,f'{family}.{role}',1102,('outside',)))
    assert not geometry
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
    counts = json.loads((BASE/'EXP1091'/'counts.json').read_text())
    size = sum(added.values())
    counts.update(newExtractedBytes=size, byLabel=added, conflicts=conflicts,
                  deltaSHA256=write(delta, sorted(output)))
    counts['remainingBytes']['extracted'] -= size
    counts['remainingResolvedFeatures'] -= size
    counts['extractedExplicitUnknown'] += sum(n for label,n in added.items() if A.labelled_unknown(label))
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
