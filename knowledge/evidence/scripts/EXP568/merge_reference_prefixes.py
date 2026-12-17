"""EXP-568. Add checked topology prefixes and angle selectors to the atlas."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,565)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def main():
    out,angles,topology = map(Path,sys.argv[1:])
    wanted = defaultdict(set)
    source = ((566,angles,angles.read_bytes()),(567,topology,lzma.decompress(topology.read_bytes())))
    for exp,path,raw in source:
        verified = json.loads((BASE/f'EXP{exp}'/'original-counts.json').read_text())
        assert hashlib.sha256(raw).hexdigest() == verified['rangesSHA256'], path
        for row in json.loads(raw):
            if exp==566:
                d,i,_,_,_,_,a,z,_=row
                allowed=('outside','sketchDimension.dimensionTailUnknown','dimensionHandleBody.tailBytesUnknown','dimensionHandleBody.threeOneWords')
                wanted[d,i,None].add((a,z,'sketchAngle.supplementSelector',exp,allowed))
            else:
                d,i,spans=row
                for a,z,k in spans:
                    allowed=('outside',)
                    wanted[d,i,None].add((a,z,'topologyReference.'+k,exp,allowed))
    prior = json.loads((BASE/'EXP565'/'counts.json').read_text())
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
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-n),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
