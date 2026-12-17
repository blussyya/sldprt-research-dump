"""EXP-554. Map direct face trailers and bounds frames."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,552)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def proposals(source):
    raw = lzma.decompress(source.read_bytes())
    status = json.loads((BASE/'EXP553'/'original-counts.json').read_text())
    assert hashlib.sha256(raw).hexdigest() == status['rangesSHA256']
    wanted = defaultdict(set)
    for d,i,k,a,z,w,*rest in json.loads(raw):
        dest = wanted[d,i,None]

        def add(p,q,label):
            assert a <= a+p < a+q <= z
            allowed = ('outside','displayMetadata') if k == 'bounds' else ('outside',)
            dest.add((a+p,a+q,k+'DirectFrame.'+label,553,allowed))

        if k=='bounds':
            assert z-a == 40 and not rest
            add(0,4,'firstFlagUnknown')
            add(4,8,'oneWord')
            add(8,12,'firstWordUnknown')
            add(12,16,'secondFlagUnknown')
            add(16,20,'thirdFlagUnknown')
            if w:
                add(20,24,'scalarF32Unknown')
                add(24,36,'unitDirection')
            else:
                add(20,36,'innerWordsUnknown')
            add(36,40,'oneWord')
        else:
            assert k=='trailer' and z-a == w and w in (42,50) and len(rest)==1
            add(0,8,'scalarF64Unknown')
            add(8,12,'flagUnknown')
            add(12,16,'earlyWordUnknown')
            add(16,20,'oneWord')
            add(20,24,'minusOne')
            add(24,26,'shortWordUnknown')
            add(26,30,'secondWordUnknown')
            add(30,34,'featureId' if rest[0] else 'possibleFeatureIdUnknown')
            if w==42:
                add(34,38,'zeroWord')
            else:
                add(34,38,'oneWord')
                add(38,42,'minusOne')
                add(42,46,'selectorUnknown')
            add(w-4,w,'copiedFaceId')
    return wanted


def main():
    out,source = map(Path,sys.argv[1:])
    wanted = proposals(source)
    verified = json.loads((BASE/'EXP552'/'counts.json').read_text())
    left = Counter(verified['remainingBytes'])
    unknown = verified['extractedExplicitUnknown']
    ledger = {(d,i):rows for d,i,rows in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS]
    added, refined, conflicts, orders = Counter(), Counter(), defaultdict(Counter), []
    for full, (_,_,_,_,streams) in read(186,'atlas').items():
        d = full[:8]
        for i,(k,size,_) in enumerate(streams):
            key = (d,i,None)
            if not (props := wanted.pop(key, ())):
                continue
            assert k == 'DisplayLists'
            rows = ledger[d,i]
            for delta in deltas:
                if patch := delta.get(key):
                    rows = merge(rows,patch,size)
            clip = plan(rows,props,conflicts)
            if clip:
                orders.append([*key,clip])
            for a,z,h,_,previous in clip:
                n = z-a
                if previous == 'outside':
                    left['extracted'] -= n
                    added[h] += n
                else:
                    assert previous == 'displayMetadata'
                    refined[h] += n
                unknown += n*(labelled_unknown(h)-labelled_unknown(previous))
    assert not wanted
    orders.sort(key=lambda x:x[:2])
    print(json.dumps(dict(deltaSHA256=write(out,orders), byLabel=added, conflicts=conflicts,
                          newExtractedBytes=sum(added.values()), refinedExtractedBytes=sum(refined.values()),
                          refinedByLabel=refined, remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          expandedExplicitUnknown=verified['expandedExplicitUnknown'],
                          remainingResolvedFeatures=verified['remainingResolvedFeatures']),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
