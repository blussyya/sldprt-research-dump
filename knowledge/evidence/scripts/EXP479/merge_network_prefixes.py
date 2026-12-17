"""Place the repeated network-blend prefixes in the original atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,477)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    fields=((2,4,'tag'),(4,83,'componentUnknown'),(83,87,'profileFeatureID'),
            (87,91,'referenceWordUnknown'),(91,115,'beforeVersionUnknown'),
            (115,127,'versionMarkers'),(127,131,'zero'),
            (131,159,'beforeUnitUnknown'),(159,167,'unit'),(167,168,'zero'),
            (168,172,'selector'),(172,176,'minusOne'),(176,180,'zero'),
            (180,182,'shortTag'),(182,188,'zero'),(188,192,'selector'),
            (192,196,'selectorPlusOne'),(196,198,'one'),(198,200,'shortTag'),
            (200,202,'selector'),(202,204,'shortTag'),(204,206,'one'),
            (206,210,'twelve'),(210,214,'one'))
    rows=json.loads((BASE/'EXP478/original.json').read_text())['ranges']
    for d,code,i,a,stop,items in rows:
        out=result[d[:8],i,None]

        def add(p,q,label):
            assert a<=p<q<=stop
            out.append((p,q,'networkBlend.'+label,478,('outside',)))

        for j,(p,h,r,z,selector,diff) in enumerate(items):
            assert r+214==z
            add(p,h,'declaration' if not j else 'shortTag')
            add(h,h+2,'shortTag')
            add(h+2,h+81,'componentUnknown')
            add(h+81,h+87,'groupWordsUnknown')
            add(h+87,r+2,'declarations' if not j else 'curveTags')
            for x,y,label in fields:
                add(r+x,r+y,label)
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP477/counts.json').read_text())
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
