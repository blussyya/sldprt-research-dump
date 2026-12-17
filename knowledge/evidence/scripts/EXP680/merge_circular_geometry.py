"""EXP-680. Add checked circular pattern centres, counts and instance ordinals."""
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
    def add(d,i,x,z,label,prior=None):
        assert x<z
        allowed = ('outside',prior,'pattern127.tailUnknown') if prior else ('outside',)
        wanted[d,i,None].add((x,z,'circularPattern.'+label,679,allowed))
    for row in json.loads(lzma.decompress(source.read_bytes()))['rows']:
        d,i,c,k,a,at,past,sketch,n,nt,slot,counts,geometry,value,unsupported=row
        if counts.get('clockwiseAtStoredCount')!=nt:
            continue
        stride, rem = divmod(past-at-2,nt)
        assert not rem and stride in (126,127,131)
        add(d,i,k-2,k,'listCount')
        add(d,i,k+18,k+20,'instanceCount')
        add(d,i,k+20,k+22,'instanceCountCopy')
        add(d,i,a-18,a-16,'centreHandleClass')
        add(d,i,a-16,a-14,'centrePointSlot')
        add(d,i,a-14,a-10,'centreHandleMinusOne')
        add(d,i,a-10,a-6,'centreHandleZeroWord')
        add(d,i,value,value+4,'integerCountDimension')
        add(d,i,at,at+2,'relationListCount')
        for x in range(at+2,past,stride):
            add(d,i,x+stride-18,x+stride-16,'previousRow')
            add(d,i,x+stride-16,x+stride-14,'nextRow')
            add(d,i,x+stride-14,x+stride-12,'ownRow')
            add(d,i,x+stride-12,x+stride-10,'instanceStep','sketchPattern.instanceFieldsUnknown')
    prior = json.loads((BASE/'EXP678'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS if n!=680]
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
