"""EXP-517. Locate older sketch trailer starts and entity limit words."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,515)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def annotations():
    out=defaultdict(list)
    source=BASE/'EXP516/original.json.xz'
    for d,i,code,sketch,start,end,fl,id_at,opts in load(source)['lists']:
        if len(opts)!=1:
            continue
        x,q,e,dp,dl,nchars,zero=opts[0]
        dest=out[d,i,None]

        def add(p,q,label,prior=('outside',)):
            assert end<=p<=q
            if p<q:
                dest.append((p,q,'earlySketchTrailer.'+label,516,prior))

        add(end,x,'finalFooterUnknown')
        if zero:
            add(x,x+4,'leadingZeroWord')
        else:
            add(x,x+4,'leadingWordUnknown')
        add(x+4,x+fl,'beforeFlagUnknown')
        add(x+fl,x+fl+4,'twoU16Words')
        add(x+fl+4,x+id_at,'beforeIdLimitsUnknown')
        old_id_fields=('outside','ordinarySketchDisplay.beforeCStringUnknown',
                       'alternateSketchDisplay.beforeCStringUnknown')
        add(x+id_at,x+id_at+4,'pointIdUpperBound',old_id_fields)
        add(x+id_at+4,x+id_at+8,'lineIdUpperBound',old_id_fields)
        add(x+id_at+8,q,'beforeCStringUnknown')
        add(q,e,'unicodeCString')
    return out


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in ATLAS_DELTAS]
    prior_result=json.loads((BASE/'EXP515/counts.json').read_text())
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
