"""EXP-662. Mark typed null and enclosing feature references."""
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
    for d,i,code,at,kind,form,word,target,cls,source_id,source_type,complete,verified,owner_id,ordered in json.loads(lzma.decompress(source.read_bytes()))['rows']:
        assert ordered and source_type=='moFR_c'
        if form=='null':
            assert word==0
            field='surfaceNaming.contextNull'
        elif form=='enclosing':
            assert word>0 and verified and source_id==owner_id and target<at
            field='surfaceNaming.enclosingFeatureRef'
        else:
            continue
        allowed=('outside','copiedNamingFrame.contextUnknown','directNameCopyFrame.contextWordUnknown',
                 'topologyNaming.wordUnknown','recovered.externalUnknown')
        wanted[d,i,None].add((at,at+2,field,661,allowed))
    prior = json.loads((BASE/'EXP656'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS if n!=662]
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
