"""EXP-590. Map alternate handle bodies and correct the earlier count label."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,588)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def main():
    out,source = map(Path,sys.argv[1:])
    raw = lzma.decompress(source.read_bytes())
    verified = json.loads((BASE/'EXP589'/'original-counts.json').read_text())
    assert hashlib.sha256(raw).hexdigest() == verified['rangesSHA256']
    wanted = defaultdict(set)
    for d,i,spans in json.loads(raw):
        for a,z,k in spans:
            label = 'variantDimensionHandleBody.'+k
            allowed = ('outside',)
            if not labelled_unknown(label):
                allowed += ('sketchDimension.afterParameterUnknown','sketchDimension.dimensionTailUnknown',
                            'sketchDimension.handlePrefixUnknown','sketchDimension.handles',
                            'sketchDimension.parameterPrefixUnknown','sketchDimension.preHandleWordUnknown')
            wanted[d,i,None].add((a,z,label,589,allowed))
    before = lzma.decompress((BASE/'EXP564'/'original-ranges.json.xz').read_bytes())
    prior_ranges = json.loads((BASE/'EXP564'/'original-counts.json').read_text())
    assert hashlib.sha256(before).hexdigest() == prior_ranges['rangesSHA256']
    for d,i,spans in json.loads(before):
        for a,z,k in spans:
            if k == 'handleCount':
                wanted[d,i,None].add((a,z,'dimensionHandleBody.preHandleIndicatorUnknown',589,
                                     ('dimensionHandleBody.handleCount',)))
    prior = json.loads((BASE/'EXP588'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS]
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
                          remainingDownstreamIdData=prior['remainingDownstreamIdData'],
                          remainingCMgr=prior['remainingCMgr'],
                          remainingDisplayLists=prior['remainingDisplayLists'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-n),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
