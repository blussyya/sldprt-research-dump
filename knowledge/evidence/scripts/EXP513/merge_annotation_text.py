"""EXP-513. Locate annotation text declarations and verified character rows."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,511)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def annotations():
    out=defaultdict(list)
    source=BASE/'EXP512/original.json.xz'
    for d,i,code,a,p,q,start,arr_end,n,head,first,cc,glyphs,distances in load(source)['annotations']:
        dest=out[d,i,None]

        def add(p,q,label):
            assert a<=p<=q
            if p<q:
                dest.append((p,q,'annotationText.'+label,512,('outside',)))

        add(a,p,'captionClassDeclaration')
        add(p,q,'captionCString')
        add(q,start,'captionSettingsUnknown')
        add(start,arr_end,'textListAndArrayDeclarations')
        add(arr_end,head,'listCount')
        add(head,head+26,'lineHeadDeclaration')
        add(head+26,first,'lineDataUnknown')
        prev=first
        for j,r,end,index in glyphs:
            assert prev<=j<r<end
            add(j,r,'characterClassTag')
            add(r,r+8,'captionCodeUnitIndexPair')
            add(r+8,r+24,'glyphMetricWordsUnknown')
            add(r+24,r+36,'remainingCharacterDataUnknown')
            add(r+36,r+38,'glyphCodeUnit')
            prev=end
    return out


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in ATLAS_DELTAS]
    prior_result=json.loads((BASE/'EXP511/counts.json').read_text())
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
