"""EXP-509. Locate ordinary sketch display lists and label their checked fields."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,506)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def annotations():
    out=defaultdict(list)
    source=BASE/'EXP508/original.json.xz'
    for d,i,code,sketch,start,n,members,segments,last in load(source)['lists']:
        dest=out[d,i,None]

        def add(p,q,label):
            assert start<=p<=q
            if p<q:
                dest.append((p,q,'ordinarySketchDisplay.'+label,508,('outside',)))

        add(start,start+10,'zeroTrailer')
        add(start+10,start+12,'outerClassTag')
        add(start+12,start+14,'count')
        assert n==len(members)==len(segments)
        for rec,(end,empty) in zip(members,segments):
            a,p,name,nv,h0,h,k,child,extra,t,fav,e=rec
            add(a,p,'classTag')
            add(p,p+151,'settingsUnknown')
            add(p+151,p+155,'viewCount')
            add(p+155,p+155+4*nv,'views')
            add(p+155+4*nv,h,'settingsUnknown')
            add(h,k,'handleClassTag')
            add(k,t[0],'handleDataUnknown')
            for x,y in zip(t,t[1:]):
                add(x,y,'unicodeCString')
            add(t[-1],fav,'placementUnknown')
            add(fav,fav+2,'favouriteClassTag')
            add(fav+2,e,'favouriteSentinels')
            p=e
            for x,y,label in [(e+70,e+142,'identityMatrix'),
                              *((e+j,e+j+4,'emptyCString') for j in empty)]:
                add(p,x,'footerUnknown')
                add(x,y,label)
                p=y
            if end is not None:
                add(p,end,'interveningUnknown')
        if last:
            a,q,r,n,flag=last
            assert a+88==q and q+82==r
            add(a,a+4,'trailerZeroWord')
            add(a+4,a+12,'beforeWordsUnknown')
            add(a+12,a+16,'twoU16Words')
            add(a+16,q,'beforeCStringUnknown')
            add(q,q+4,'emptyCString')
            add(q+4,r,'betweenCStringAndRegionsUnknown')
            add(r,r+2,'regionClassTag' if n is not None else 'regionNullTag')
            if n is not None:
                add(r+2,r+4,'regionCount')
    for d,i,code,start,t,a,z,np,nl,dp,dl in load(BASE/'EXP507/original.json.xz')['lists']:
        assert dl==1
        out[d,i,None].append((t+24,t+28,'sketchDisplayFooter.lineIdLimit',507,
                              ('outside','sketchDisplayFooter.beforeCStringUnknown')))
    return out


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in ATLAS_DELTAS]
    prior_result=json.loads((BASE/'EXP506/counts.json').read_text())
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
