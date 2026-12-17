"""EXP-520. Locate annotation and attachment coordinate triplets."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,517)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def annotations():
    out=defaultdict(list)
    source=BASE/'EXP519/original.json.xz'
    for d,i,code,name,a,p,same,zero,hits in load(source)['points']:
        dest=out[d,i,None]

        def add(x,y,label):
            assert a<=x<=y
            if x<y:
                dest.append((x,y,'annotationPoint.'+label,519,('outside',)))

        add(a,p,name+'PointClassDeclaration')
        add(p,p+24,name+'PointTriplet')
        if same:
            add(p+24,p+48,name+'RepeatedTriplet')
        elif zero:
            add(p+24,p+48,name+'FollowingZeroTriplet')
    return out


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in ATLAS_DELTAS]
    prior_result=json.loads((BASE/'EXP517/counts.json').read_text())
    left=Counter(prior_result['remainingBytes'])
    unknown=prior_result['extractedExplicitUnknown']
    added,refined,skipped=Counter(),Counter(),defaultdict(Counter)
    edits=[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,n,_) in enumerate(streams):
            key=(d[:8],i,None)
            proposals=wanted.pop(key,[])
            if not proposals:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            rows=ledger[d[:8],i]
            for change in deltas:
                rows=merge(rows,change.get(key,[]),n)
            edit=plan(rows,proposals,skipped)
            if not edit:
                continue
            edits.append([*key,edit])
            for p,q,label,_,previous in edit:
                if previous=='outside':
                    added[label]+=q-p
                    left['extracted']-=q-p
                else:
                    refined[previous]+=q-p
                    assert labelled_unknown(previous)
                    unknown-=q-p
                if labelled_unknown(label):
                    unknown+=q-p
    assert not wanted
    edits.sort(key=lambda x:(x[0],x[1]))
    new=sum(added.values())
    print(json.dumps(dict(deltaSHA256=write(out,edits),newExtractedBytes=new,
                          addedByLabel=added,refinedUnknownByOldLabel=refined,conflicts=skipped,
                          remainingBytes=left,extractedExplicitUnknown=unknown,
                          remainingResolvedFeatures=prior_result['remainingResolvedFeatures']-new),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
