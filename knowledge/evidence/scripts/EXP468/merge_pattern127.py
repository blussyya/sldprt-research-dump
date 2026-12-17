"""Add counted patterned-relation fields to the original offset map."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,466)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    fields=((0,8,'startUnknown'),(8,12,'signedSentinel'),(12,29,'prefixUnknown'),
            (29,33,'type'),(33,43,'handleHeaderUnknown'),(43,45,'firstTag'),
            (45,47,'firstSlot'),(47,51,'firstSentinel'),(51,55,'firstZero'),
            (55,57,'secondTag'),(57,59,'secondSlot'),(59,63,'secondSentinel'),
            (63,67,'secondZero'),(67,109,'linkPrefixUnknown'),
            (109,111,'predecessor'),(111,113,'successor'),(113,115,'ownIndex'),
            (115,127,'tailUnknown'))
    for d,code,i,a,p,z,n,sketch,recip,loops,g in json.loads(
            (BASE/'EXP467/original.json').read_text())['offsets']:
        assert p==a+2 and z==p+127*n and n==recip==sum(loops)
        out=result[d[:8],i,None]
        out.append((a,p,'pattern127.count',467,('outside',)))
        for q in range(p,z,127):
            out.extend((q+x,q+y,'pattern127.'+label,467,('outside',))
                       for x,y,label in fields)
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP466/counts.json').read_text())
    left=Counter(extracted=old['remainingBytes']['extracted'],
                 expanded=old['remainingBytes']['expanded'])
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
                          remainingResolvedFeatures=old["remainingResolvedFeatures"]-sum(added.values())),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
