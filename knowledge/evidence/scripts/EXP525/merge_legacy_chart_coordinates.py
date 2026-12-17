"""EXP-525. Relabel checked expanded display coordinates in the byte maps."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,523)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def annotations():
    out=defaultdict(list)
    for d,i,j,code,a,z,n,p,q,u,v,yes,_ in json.loads(
            lzma.decompress((BASE/'EXP524/ranges.json.xz').read_bytes()))['ranges']:
        assert q-p==v-u==4*n
        if yes:
            out[d,i,j].extend((
                (p,q,'expandedDisplay.firstChartCoordinateF32',524,
                 ('outside','expandedDisplay.firstScalarsUnknown')),
                (u,v,'expandedDisplay.secondChartCoordinateF32',524,
                 ('outside','expandedDisplay.secondScalarsUnknown'))))
    return out


def main(out):
    wanted=annotations()
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is not None}
             for n in ATLAS_DELTAS]
    prev=json.loads((BASE/'EXP523/counts.json').read_text())
    added,refined,skipped=Counter(),Counter(),defaultdict(Counter)
    changes=[]
    remaining=Counter(prev['remainingBytes'])
    prior_unknown=0
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,n,parts) in enumerate(streams):
            for j,segment in enumerate(parts):
                key=(d[:8],i,j)
                base=segment[-1]
                size=segment[4]
                for delta in deltas:
                    patch=delta.pop(key,None)
                    if patch:
                        base=merge(base,patch,size)
                prior_unknown+=sum(q-p for p,q,label,*_ in base if labelled_unknown(label))
                if not (proposed:=wanted.pop(key,[])):
                    continue
                edit=plan(base,proposed,skipped)
                if not edit:
                    continue
                changes.append([*key,edit])
                for p,q,label,_,old in edit:
                    if old=='outside':
                        added[label]+=q-p
                        remaining['expanded']-=q-p
                    else:
                        assert labelled_unknown(old)
                        refined[old]+=q-p
    assert not wanted and all(not d for d in deltas)
    changes.sort(key=lambda r:r[:3])
    print(json.dumps(dict(deltaSHA256=write(out,changes),
                          remainingBytes=remaining,expandedBytesAdded=sum(added.values()),
                          refinedUnknownByOldLabel=refined,conflicts=skipped,
                          expandedExplicitUnknownBefore=prior_unknown,
                          expandedExplicitUnknown=prior_unknown-sum(refined.values()),
                          extractedExplicitUnknown=prev['extractedExplicitUnknown'],
                          remainingResolvedFeatures=prev['remainingResolvedFeatures']),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
