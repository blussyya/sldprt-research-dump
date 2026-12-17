"""Place the counted three-point angle envelopes in the original atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,482)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    rows=json.loads((BASE/'EXP483/original.json').read_text())['ranges']
    for d,code,i,a,decl,p,end,count,items,_,_ in rows:
        if count!=len(items):
            continue
        out=result[d[:8],i,None]

        def add(x,y,label):
            assert a<=x<=y<=end
            if x!=y:
                out.append((x,y,'threePointEnvelope.'+label,483,('outside',)))

        add(a,decl,'count')
        add(decl,p,'declaration')
        prev=None
        for start,n,v,kind,handles,stop,form,flag,tail,slots in items:
            if prev is not None:
                assert start==prev+4
                add(prev,prev+2,'betweenWordUnknown')
                add(prev+2,start,'classTag')
            add(start,n,'namedParameter')
            add(n,v,'parameterHeaderUnknown')
            add(v,v+8,'angleF64')
            add(v+8,kind,'beforeTypeUnknown')
            add(kind,kind+4,'type')
            add(kind+4,kind+6,'form')
            add(kind+6,kind+8,'flagUnknown')
            add(kind+8,handles,'zero')
            for h in range(handles,stop,12):
                add(h,h+2,'handleTag')
                add(h+2,h+4,'slot')
                add(h+4,h+8,'minusOne')
                add(h+8,h+12,'zero')
            prev=stop
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP482/counts.json').read_text())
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
