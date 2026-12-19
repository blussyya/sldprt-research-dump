"""Map checked tuple copies without replacing earlier field assignments."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous',BASE/'EXP1127'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def main(delta, source):
    rows = json.loads(lzma.decompress(source.read_bytes()))['rows']
    wanted = defaultdict(set)
    h = 'c613782b'
    for r in rows:
        if not r['matchedStates']:
            continue
        assert r['file'].startswith(h) and not any(q['states'] for q in r['moved'])
        k = h,r['stream'],None
        assert r['nativeType'] in (81,83) and r['end'] == r['at']+28
        name = 'preloadedSideName' if r['nativeType'] == 83 else 'preloadedCapName'
        for off,j in ((16,5),(20,6),(24,7)):
            p = r['at']+off
            wanted[k].add((p,p+4,name+'.nativeIntegerWord'+str(j)))
    prior = [{(d,i,j):rs for d,i,j,rs in checked(n,'delta') if j is None and d==h}
             for n in A.ATLAS_DELTAS]
    ledger = {(d,i):rs for d,i,rs in read(186,'ledger') if d==h}
    counts = json.loads((BASE/'EXP1127'/'counts.json').read_text())
    counts.pop('comparedBytesBeforeAtlas',None)
    atlas = next(v for d,v in read(186,'atlas').items() if d.startswith(h))[-1]
    added, refined, overlaps = Counter(), Counter(), defaultdict(Counter)
    out = []
    for key,requests in sorted(wanted.items()):
        d,i,_ = key
        kind,size,_ = atlas[i]
        assert kind == 'Config-N-ResolvedFeatures'
        rows = ledger[d,i]
        for layer in prior:
            if rs := layer.get(key):
                rows = merge(rows,rs,size)
        allowed = tuple({'outside',*(l for _,_,l,*_ in rows if A.labelled_unknown(l))})
        chose = plan(rows,[(a,z,l,1129,allowed)for a,z,l in requests],overlaps)
        if chose:
            out.append([*key,chose])
        for a,z,label,_,old in chose:
            if old == 'outside':
                added[label] += z-a
            else:
                assert A.labelled_unknown(old)
                refined[label] += z-a
    n, ref = sum(added.values()), sum(refined.values())
    counts.update(newExtractedBytes=n, refinedExtractedBytes=ref, byLabel=added, refinedByLabel=refined,
                  byStream={'Config-N-ResolvedFeatures': n}, affectedStreams=len(out), conflicts=overlaps, deltaSHA256=write(delta,out))
    counts['remainingBytes']['extracted'] -= n
    counts['remainingResolvedFeatures'] -= n
    counts['extractedExplicitUnknown'] -= ref
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
