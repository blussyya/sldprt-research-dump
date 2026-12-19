"""Mark the direct naming rows that continue verified topology prefixes."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def request(source):
    data=json.loads(lzma.decompress(source.read_bytes()))
    wanted=defaultdict(set)
    proof=data['counts']
    assert proof['gaps']==proof['allRowsThroughUniqueTopology'] and proof['shiftedIdentity']==0
    for r in data['rows']:
        a,z=r['at'],r['end']
        assert a+4==r['tagAt'] and a+20==z and r['anchor']<a<z<=r['anchorEnd']
        group=wanted[r['file'][:8],r['stream'],None]
        feature='indexedFeatureId' if r['indexedFeature'] else 'unresolvedFeatureWordUnknown'
        for x,y,name in (
            (0,4,'precedingLeafWordUnknown'),(4,6,'shortClassTag'),(6,8,'zeroContext'),
            (8,10,'featureClassTag'),(10,12,'documentSlotUnknown'),(12,16,feature),
            (16,20,'storedSecondPurposeUnknown')
        ):
            group.add((a+x,a+y,'directNameContinuation.'+name,1235,('outside',)))
    return wanted


def main(proof, dest):
    wanted=request(proof)
    base={(d,i): v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1235]
    counts=json.loads((BASE/'EXP1233'/'counts.json').read_text())
    adds,retained=Counter(),defaultdict(Counter)
    out=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        d=h[:8]
        for i,(kind,length,_) in enumerate(streams):
            key=d,i,None
            terms=wanted.pop(key,None)
            if not terms:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            current=base.pop((d,i))
            for layer in prior:
                if v:=layer.pop(key,None):
                    current=merge(current,v,length)
            patch=plan(current,sorted(terms),retained)
            if patch:
                out.append([*key,patch])
            for a,z,new,_,old in patch:
                assert old=='outside'
                adds[new]+=z-a
    assert not wanted and not base and not any(prior)
    n=sum(adds.values())
    u=sum(v for name,v in adds.items() if labelled_unknown(name))
    counts.update(newExtractedBytes=n,refinedExtractedBytes=0,explicitUnknownChange=u,
                  byLabel=adds,refinedByLabel={},affectedStreams=len(out),conflicts=retained,
                  deltaSHA256=write(dest,sorted(out)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=u
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
