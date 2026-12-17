"""EXP-536. Map the new counted display frames and type-43 sketches."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,531)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown
from merge_extended_dimensions import annotations as dimension_annotations


def annotations(displays,angles):
    out=defaultdict(list)
    for key,rows in dimension_annotations(angles).items():
        for p,q,label,exp,allowed in rows:
            if allowed!=('sketchDimension.handleCount',):
                out[key].append((p,q,label,534,allowed))
    for d,i,code,sketch,start,n,members,segments,last in json.loads(lzma.decompress(displays.read_bytes())):
        dest=out[d,i,None]

        def add(p,q,label):
            assert start<=p<=q
            if p<q:
                dest.append((p,q,'reopenedSketchDisplay.'+label,533,('outside',)))

        add(start,start+10,'zeroTrailer')
        add(start+10,start+12,'outerClassTag')
        add(start+12,start+14,'count')
        assert n==len(members)==len(segments)
        for rec,(end,empty) in zip(members,segments):
            a,p,name,nv,h0,h,k,child,extra,t,fav,tag_end,e,style=rec
            add(a,p,'classTag')
            add(p,p+151,'settingsUnknown')
            add(p+151,p+155,'viewCount')
            add(p+155,p+155+4*nv,'views')
            if style:
                x,y,u,v,_=style
                add(p+155+4*nv,x,'settingsUnknown')
                add(x,y,'styleClassTag')
                add(y,u,'styleCString')
                add(u,v,'styleDataUnknown')
                add(v,h,'settingsUnknown')
            else:
                add(p+155+4*nv,h,'settingsUnknown')
            add(h,k,'handleClassTag')
            add(k,t[0],'handleDataUnknown')
            for q,z in zip(t,t[1:]):
                add(q,z,'unicodeCString')
            add(t[-1],fav,'placementUnknown')
            add(fav,tag_end,'favouriteClassTag')
            add(tag_end,e,'favouriteSentinels')
            p=e
            for x,y,label in [(e+70,e+142,'identityMatrix'),
                              *((e+j,e+j+4,'emptyCString') for j in empty)]:
                assert end is None or y<=end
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
    return out


def main(displays,angles,out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations(displays,angles)
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is None}
            for n in ATLAS_DELTAS]
    prior=json.loads((BASE/'EXP531/counts.json').read_text())
    left=Counter(prior['remainingBytes'])
    unknown=prior['extractedExplicitUnknown']
    added,refined,conflicts,edits=Counter(),Counter(),defaultdict(Counter),[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(family,n,_) in enumerate(streams):
            key=d[:8],i,None
            if not (props:=wanted.pop(key,[])):
                continue
            assert family=='Config-N-ResolvedFeatures'
            old=ledger[d[:8],i]
            for delta in deltas:
                if patch:=delta.get(key):
                    old=merge(old,patch,n)
            edit=plan(old,props,conflicts)
            if edit:
                edits.append([*key,edit])
            for p,q,label,exp,before in edit:
                if before=='outside':
                    added[exp]+=q-p
                    left['extracted']-=q-p
                else:
                    assert before=='sketchDimension.handleCount'
                    refined[before]+=q-p
                unknown+=(q-p)*labelled_unknown(label)
    assert not wanted
    edits.sort(key=lambda r:r[:2])
    new=sum(added.values())
    print(json.dumps(dict(deltaSHA256=write(out,edits),newExtractedBytes=new,
                          addedByExperiment=added,refinedByOldLabel=refined,conflicts=conflicts,remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-new),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
