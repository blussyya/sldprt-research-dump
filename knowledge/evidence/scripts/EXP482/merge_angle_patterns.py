"""Place the checked angle and relation groups in the original atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,479)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    angles=json.loads((BASE/'EXP480/original.json').read_text())['ranges']
    for d,code,i,a,decl,p,first,second,c1,singles,c2,pairs,end,_,_,_ in angles:
        out=result[d[:8],i,None]

        def add(x,y,label):
            assert a<=x<=y<=end
            if x!=y:
                out.append((x,y,'threePointGroup.'+label,480,('outside',)))

        add(a,decl,'count')
        add(decl,p,'classDeclaration')
        for start,row in ((p,first),(first[3]+4,second)):
            name,value,kind,stop,_,_=row
            add(start,name,'namedParameter')
            add(name,value,'parameterHeaderUnknown')
            add(value,value+8,'angleF64')
            add(value+8,kind,'beforeTypeUnknown')
            add(kind,kind+4,'type')
            add(kind+4,kind+12,'handleHeaderUnknown')
            for h in range(kind+12,stop,12):
                add(h,h+2,'handleTag')
                add(h+2,h+4,'slot')
                add(h+4,h+8,'minusOne')
                add(h+8,h+12,'zero')
        add(first[3],first[3]+2,'firstTailWordUnknown')
        add(first[3]+2,first[3]+4,'angleTag')
        add(second[3],c1,'secondTailWordUnknown')
        add(c1,c1+2,'singleCount')
        add(c2,c2+2,'pairCount')
        for start,stop,kind,_ in singles:
            add(start,start+8,'singlePrefixUnknown')
            add(start+8,start+12,'minusOne')
            add(start+12,start+29,'singleHeaderUnknown')
            add(start+29,start+33,'type')
            add(start+33,start+43,'handleHeaderUnknown')
            add(start+43,start+45,'handleTag')
            add(start+45,start+47,'slot')
            add(start+47,start+51,'minusOne')
            add(start+51,stop,'zero')
        for start,stop,kind in pairs:
            add(start,start+8,'pairPrefixUnknown')
            add(start+8,start+12,'minusOne')
            add(start+12,start+29,'pairHeaderUnknown')
            add(start+29,start+33,'type')
            add(start+33,start+43,'handleHeaderUnknown')
            for h in (start+43,start+55):
                add(h,h+2,'handleTag')
                add(h+2,h+4,'slot')
                add(h+4,h+8,'minusOne')
                add(h+8,h+12,'zero')
            add(start+67,stop-4,'pairTailUnknown')
            add(stop-4,stop,'extraMinusOne')

    patterns=json.loads((BASE/'EXP481/original.json').read_text())['ranges']
    fields=((0,8,'prefixUnknown'),(8,12,'minusOne'),(12,29,'beforeTypeUnknown'),
            (29,33,'type'),(33,35,'form'),(35,37,'flag'),(37,43,'handleHeaderUnknown'),
            (43,45,'handleTag'),(45,47,'slot'),(47,51,'minusOne'),(51,55,'zero'),
            (55,57,'handleTag'),(57,59,'slot'),(59,63,'minusOne'),(63,67,'zero'),
            (67,107,'beforeLinksUnknown'),(107,111,'extraMinusOne'),
            (111,113,'beforeLinksWordUnknown'),(113,117,'linkWords'),
            (117,119,'ownIndex'),(119,131,'tailUnknown'))
    for d,code,i,a,p,end,rows,_ in patterns:
        out=result[d[:8],i,None]
        out.append((a,p,'pattern131.count',481,('outside',)))
        for j,(r,_,_,own,_) in enumerate(rows):
            assert j==own and r==p+j*131
            out.extend((r+x,r+y,'pattern131.'+label,481,('outside',))
                       for x,y,label in fields)
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP479/counts.json').read_text())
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
