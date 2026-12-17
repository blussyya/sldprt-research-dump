"""EXP-678. Add checked linear pattern spacing, direction and relation row fields."""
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
    def add(d,i,x,z,label):
        assert x<z
        allowed = ('outside','sketchPattern.instanceFieldsUnknown') if label=='instanceStep' else ('outside',)
        wanted[d,i,None].add((x,z,'linearPattern.'+label,677,allowed))
    for row in json.loads(lzma.decompress(source.read_bytes()))['rows']:
        d,i,c,sketch,k,a,v,spacing,at,past,count,n,good,*_=row
        if good.get('sameTypeUnique')!=n:
            continue
        assert past==at+2+n*126
        add(d,i,k-2,k,'listCount')
        add(d,i,k+14,k+16,'firstCount')
        add(d,i,k+16,k+18,'secondCount')
        add(d,i,k+18,k+20,'firstCountCopy')
        add(d,i,k+20,k+22,'secondCountCopy')
        add(d,i,k+26,k+42,'directionXY')
        add(d,i,v,v+4,'integerCountDimension')
        add(d,i,spacing,spacing+8,'stepMetres')
        add(d,i,at,at+2,'relationListCount')
        for x in range(at+2,past,126):
            add(d,i,x,x+28,'relationPrefixUnknown')
            add(d,i,x+28,x+32,'relationType')
            add(d,i,x+32,x+42,'relationBeforeHandlesUnknown')
            for h in (42,54):
                add(d,i,x+h,x+h+2,'handleClassTag')
                add(d,i,x+h+2,x+h+4,'handleSlot')
                add(d,i,x+h+4,x+h+8,'handleMinusOne')
                add(d,i,x+h+8,x+h+12,'handleZeroWord')
            add(d,i,x+66,x+74,'afterHandleUnknown')
            add(d,i,x+74,x+82,'pairMinusOneWords')
            add(d,i,x+82,x+108,'rowMiddleUnknown')
            add(d,i,x+108,x+110,'previousRow')
            add(d,i,x+110,x+112,'nextRow')
            add(d,i,x+112,x+114,'ownRow')
            add(d,i,x+114,x+116,'instanceStep')
            add(d,i,x+116,x+126,'rowTailUnknown')
    prior = json.loads((BASE/'EXP676'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS if n!=678]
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
