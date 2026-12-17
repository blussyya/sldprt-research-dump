"""Place the counted loft synchronization list in the original atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,475)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    fields=((0,4,'profileTags'),(4,83,'componentUnknown'),
            (83,87,'profileFeatureID'),(87,91,'referenceWordUnknown'),
            (91,115,'beforeVersionUnknown'),(115,127,'versionMarkers'),
            (127,131,'zero'),(131,135,'version'),(135,175,'contactUnknown'),
            (175,183,'profileParameter'),(183,187,'one'),
            (187,191,'selectorUnknown'),(191,199,'ordinalPair'),
            (199,207,'unit'),(207,209,'linkWordUnknown'),
            (209,213,'profileTags'),(213,292,'componentUnknown'),
            (292,296,'profileFeatureID'),(296,300,'referenceWordUnknown'),
            (300,324,'beforeVersionUnknown'),(324,336,'versionMarkers'),
            (336,340,'zero'),(340,344,'version'),(344,485,'tailUnknown'))
    rows=json.loads((BASE/'EXP476/original.json').read_text())['ranges']
    for d,code,i,a,first,p,z,items,cycles in rows:
        out=result[d[:8],i,None]

        def add(p,q,label):
            assert a<=p<q<=z
            out.append((p,q,'loftSynchronization.'+label,476,('outside',)))

        add(a,a+2,'count')
        add(first,p,'declaration')
        for j,(r,param,flag) in enumerate(items):
            assert r==p+j*487
            if j:
                add(r-2,r,'reusedTag')
            for x,y,label in fields:
                add(r+x,r+y,label)
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP475/counts.json').read_text())
    left=Counter(old['remainingBytes'])
    unknown=old['extractedExplicitUnknown']
    added=Counter()
    conflicts=defaultdict(Counter)
    edits=[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,n,_) in enumerate(streams):
            key=(d[:8],i,None)
            requests=wanted.pop(key,None)
            if not requests:
                continue
            prior=ledger[d[:8],i]
            for change in delta:
                prior=merge(prior,change.get(key,[]),n)
            edit=plan(prior,requests,conflicts)
            if not edit:
                continue
            edits.append([*key,edit])
            for p,q,label,_,previous in edit:
                assert previous=='outside'
                added[label]+=q-p
                left['extracted']-=q-p
                if labelled_unknown(label):
                    unknown+=q-p
    assert not wanted
    edits.sort(key=lambda row:(row[0],row[1]))
    print(json.dumps(dict(deltaSHA256=write(out,edits),newExtractedBytes=sum(added.values()),
                          addedByLabel=added,conflicts=conflicts,remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          remainingResolvedFeatures=old['remainingResolvedFeatures']-sum(added.values())),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
