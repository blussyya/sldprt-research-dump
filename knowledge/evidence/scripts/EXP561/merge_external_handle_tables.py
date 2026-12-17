"""EXP-561. Add the offset and fit-spline handle tables to the atlas."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,554)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def main():
    out,source = map(Path,sys.argv[1:])
    raw = lzma.decompress(source.read_bytes())
    check = json.loads((BASE/'EXP560'/'original-counts.json').read_text())
    assert hashlib.sha256(raw).hexdigest() == check['rangesSHA256']
    wanted = defaultdict(set)
    for d,i,code,spans in json.loads(raw):
        for a,z,kind in spans:
            wanted[d,i,None].add((a,z,'externalHandleTable.'+kind,560,('outside',)))
    status = json.loads((BASE/'EXP554'/'counts.json').read_text())
    previous = Counter(status['remainingBytes'])
    ledger = {(d,i):rows for d,i,rows in read(186,'ledger')}
    deltas = [{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is None} for n in ATLAS_DELTAS]
    added,conflicts,patches = Counter(),defaultdict(Counter),[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        d = d[:8]
        for i,(name,size,_) in enumerate(streams):
            key = (d,i,None)
            if not (replacement:=wanted.pop(key,())):
                continue
            assert name=='Config-N-ResolvedFeatures'
            rows = ledger[d,i]
            for state in deltas:
                if frame:=state.get(key):
                    rows = merge(rows,frame,size)
            patch = plan(rows,replacement,conflicts)
            if patch:
                patches.append([*key,patch])
            for a,z,label,_,before in patch:
                assert before=='outside'
                added[label] += z-a
    assert not wanted
    patches.sort(key=lambda r:r[:2])
    n = sum(added.values())
    previous['extracted'] -= n
    extra = sum(v for k,v in added.items() if labelled_unknown(k))
    print(json.dumps(dict(deltaSHA256=write(out,patches), byLabel=added, conflicts=conflicts,
                          newExtractedBytes=n, remainingBytes=previous,
                          extractedExplicitUnknown=status['extractedExplicitUnknown']+extra,
                          expandedExplicitUnknown=status['expandedExplicitUnknown'],
                          remainingResolvedFeatures=status['remainingResolvedFeatures']-n),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
