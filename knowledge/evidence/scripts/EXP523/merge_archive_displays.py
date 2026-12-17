"""EXP-523. Locate display objects outside the counted sketch lists."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,520)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def annotations():
    out=defaultdict(list)
    source=BASE/'EXP522/original.json.xz'
    for d,i,code,r,places in load(source)['ranges']:
        dest=out[d,i,None]
        a,p,name,n,h0,h,k,typ,ext,text,fav,tag_end,footer=r

        def add(x,y,label):
            assert a<=x<=y
            if x<y:
                dest.append((x,y,'archiveDisplay.'+label,522,('outside',)))

        add(a,p,'displayClassTag')
        add(p,p+151,'settingsUnknown')
        add(p+151,p+155,'viewCount')
        add(p+155,p+155+4*n,'viewIds')
        add(p+155+4*n,h,'settingsUnknown')
        add(h,k,'handleClassTag')
        add(k,text[0],'handlePayloadUnknown')
        for x,y in zip(text,text[1:]):
            add(x,y,'unicodeCString')
        add(text[-1],fav,'placementUnknown')
        add(fav,tag_end,'favouriteClassTag')
        add(tag_end,footer,'favouriteSentinels')
        add(footer,footer+70,'beforeMatrixUnknown')
        add(footer+70,footer+142,'identityMatrix')
        for x in places:
            add(footer+x,footer+x+4,'emptyCString')
    return out


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in ATLAS_DELTAS]
    prior_result=json.loads((BASE/'EXP520/counts.json').read_text())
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
