"""EXP-682. Place checked two-direction linear pattern geometry."""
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
    out,source=map(Path,sys.argv[1:])
    wanted=defaultdict(set)
    def add(d,i,x,z,label,prior=()):
        assert x<z
        wanted[d,i,None].add((x,z,'dualLinearPattern.'+label,681,('outside',*prior)))
    for row in json.loads(lzma.decompress(source.read_bytes()))['rows']:
        d,i,c,sketch,k,a,v,s1,j,a2,v2,s2,at,past,n1,n2,n,slotMode,summary,*_=row
        if summary.get('match')!=n or slotMode:
            continue
        stride,rem=divmod(past-at-2,n)
        assert not rem and stride in (126,127)
        add(d,i,k-2,k,'listCount')
        for x in (k,j):
            add(d,i,x+14,x+16,'firstCount')
            add(d,i,x+16,x+18,'secondCount')
            add(d,i,x+18,x+20,'firstCountCopy')
            add(d,i,x+20,x+22,'secondCountCopy')
            add(d,i,x+26,x+42,'directionXY')
        add(d,i,v,v+4,'firstCountDimension')
        add(d,i,v2,v2+4,'secondCountDimension')
        add(d,i,s1,s1+8,'firstStepMetres')
        add(d,i,s2,s2+8,'secondStepMetres')
        add(d,i,at,at+2,'relationListCount')
        for x in range(at+2,past,stride):
            allow=('sketchPattern.instanceFieldsUnknown','pattern127.tailUnknown')
            add(d,i,x+stride-8,x+stride-6,'firstOrdinal',allow)
            add(d,i,x+stride-4,x+stride-2,'secondOrdinal',allow)
    prior = json.loads((BASE/'EXP680'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS if n!=682]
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
