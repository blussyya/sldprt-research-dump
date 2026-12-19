"""Mark preceding leaf words that agree with a complete native face suffix."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def request(runs, proof):
    rows={(r['file'][:8],r['stream'],r['at']):r for r in load(runs)['rows']}
    src=load(proof)
    assert src['counts']['shiftedPreceding']==0
    wanted=defaultdict(set)
    for r in src['rows']:
        h,i,a=(r[k] for k in ('file','stream','at'))
        name=rows.pop((h,i,a))
        assert r['followingFeature']==name['feature'] and name['tagAt']==a+4
        if any(hit[0]=='face' and hit[3]==1 for _,_,hits in r['P'] for hit in hits):
            assert not any(r['ctrl'])
            wanted[h,i,None].add((a,a+4,'directNameContinuation.precedingNativeFaceNameKey',1236,
                                   ('directNameContinuation.precedingLeafWordUnknown',)))
    assert not rows
    assert sum(map(len,wanted.values()))==src['counts']['precedingOneWordSuffix']
    return wanted


def main(runs, proof, out):
    wanted=request(runs,proof)
    base={(h,i): rows for h,i,rows in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j): rows for h,i,j,rows in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1236]
    counts=json.loads((BASE/'EXP1235'/'counts.json').read_text())
    refined,kept=Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            requests=wanted.pop(key,None)
            if not requests:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            current=base.pop((h,i))
            for stage in prior:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,size)
            patch=plan(current,sorted(requests),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,new,_,old in patch:
                assert labelled_unknown(old) and not labelled_unknown(new)
                refined[new]+=z-a
    assert not wanted and not base and not any(prior)
    total=sum(refined.values())
    counts.update(newExtractedBytes=0,refinedExtractedBytes=total,explicitUnknownChange=-total,
                  byLabel={},refinedByLabel=refined,affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(out,sorted(changes)))
    counts['extractedExplicitUnknown']-=total
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
