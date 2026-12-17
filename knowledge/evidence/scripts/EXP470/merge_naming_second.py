"""Assign checked naming-row creation seconds to the original offset map."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,468)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    fields=((0,2,'tag'),(2,4,'wordUnknown'),(4,6,'nestedTag'),
            (6,8,'archiveReferenceUnknown'),(8,12,'featureId'),
            (12,16,'creationSecond'),(16,20,'ordinalUnknown'))
    for d,code,i,a,z,n,has,match,copy,_,_ in json.loads(
            (BASE/'EXP469/counts.json').read_text())['ranges']:
        if not match:
            continue
        assert has and z==a+2+20*n
        out=result[d[:8],i,None]
        if not copy:
            out.append((a,a+2,'namingList.count',469,('outside',)))
        for q in range(a+2,z,20):
            for x,y,label in fields:
                if copy and label!='creationSecond':
                    continue
                out.append((q+x,q+y,'namingList.'+label,469,
                            ('outside','namingList.secondWordUnknown')))
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP468/counts.json').read_text())
    left=Counter(extracted=old['remainingBytes']['extracted'],
                 expanded=old['remainingBytes']['expanded'])
    unknown=old['extractedExplicitUnknown']
    added=Counter()
    refined=Counter()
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
                if previous=='outside':
                    added[label]+=q-p
                    left['extracted']-=q-p
                else:
                    assert previous=='namingList.secondWordUnknown'
                    refined[label]+=q-p
                    unknown-=q-p
                if labelled_unknown(label):
                    unknown+=q-p
    assert not wanted
    edits.sort(key=lambda row:(row[0],row[1]))
    print(json.dumps(dict(deltaSHA256=write(out,edits),newExtractedBytes=sum(added.values()),
                          addedByLabel=added,refinedByLabel=refined,conflicts=conflicts,remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          remainingResolvedFeatures=old["remainingResolvedFeatures"]-sum(added.values())),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
