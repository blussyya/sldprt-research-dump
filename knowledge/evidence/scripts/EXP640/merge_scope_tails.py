"""EXP-640. Add scoped owner fields and measured sketch bounds."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def main():
    out,tail = map(Path,sys.argv[1:])
    wanted = defaultdict(set)
    source = BASE/'EXP639'
    raw=lzma.decompress(tail.read_bytes())
    verified=json.loads((source/'original-counts.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==verified['rangesSHA256']
    for digest,i,spans in json.loads(raw):
        for a,z,k in spans:
            wanted[digest[:8],i,None].add((a,z,'sweptScopeTail.'+k,639,('outside',)))
    boxes=json.loads((BASE/'EXP638'/'original-results.json').read_text())['rows']
    for row in boxes:
        if row[7]!='loopResult' or row[8] is None or row[8]>1e-9:
            continue
        start=row[-1]
        for j,label in enumerate(('highX','lowX','highY','lowY')):
            a=start+8*j
            wanted[row[0],row[1],None].add((a,a+8,'facePlanePose.sketchBounds.'+label,638,
                                          ('facePlanePose.tailUnknown',)))
    prior = json.loads((BASE/'EXP637'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS if n!=640]
    changes,conflicts,added,refined = [],defaultdict(Counter),Counter(),Counter()
    explicit = 0
    for sha,(_,_,_,_,streams) in read(186,'atlas').items():
        d = sha[:8]
        for i,(kind,size,_) in enumerate(streams):
            key = (d,i,None)
            if not (proposals:=wanted.pop(key,())):
                continue
            assert kind=='Config-N-ResolvedFeatures'
            rows = ledger[d,i]
            for layout in deltas:
                if p:=layout.get(key):
                    rows = merge(rows,p,size)
            clip = plan(rows,proposals,conflicts)
            if clip:
                changes.append([*key,clip])
            for a,z,k,_,previous in clip:
                if previous=='outside':
                    added[k] += z-a
                else:
                    refined[k] += z-a
                explicit += (z-a)*(labelled_unknown(k)-labelled_unknown(previous))
    assert not wanted
    changes.sort(key=lambda r:r[:2])
    n = sum(added.values())
    remainder = Counter(prior['remainingBytes'])
    remainder['extracted'] -= n
    print(json.dumps(dict(deltaSHA256=write(out,changes), byLabel=added, conflicts=conflicts,
                          newExtractedBytes=n, refinedExtractedBytes=sum(refined.values()),
                          refinedByLabel=refined, remainingBytes=remainder,
                          extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
                          expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                          remainingDownstreamIdData=prior['remainingDownstreamIdData'],
                          remainingCMgr=prior['remainingCMgr'],
                          remainingVisualStates=prior['remainingVisualStates'],
                          remainingExpanded=prior['remainingExpanded'],
                          remainingDisplayLists=prior['remainingDisplayLists']),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
