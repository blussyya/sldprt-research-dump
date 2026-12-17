"""Place the verified long-line sketch arrays in the original atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,470)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    rows=json.loads((BASE/'EXP471/original.json').read_text())['ranges']
    for d,code,i,a,z,points,lines,arcs,extended,_,_ in rows:
        out=result[d[:8],i,None]
        long={r[1] for r in extended}

        def add(p,q,label):
            assert a<=p<=q<=z
            if p!=q:
                out.append((p,q,'longLineSketch.'+label,471,('outside',)))

        add(a,a+2,'pointCount')
        add(a+2,points[0][1],'reservedUnknown')
        for kind,p,q,data,flag in points:
            add(p,flag,'pointAttributesUnknown')
            add(flag,flag+4,'flags')
            add(flag+4,data,'pointScaleTailUnknown')
            add(data,data+2,'pointKind')
            add(data+2,data+18,'pointXY')
            if kind=='x':
                add(data+18,data+20,'cornerKind')
                add(data+20,data+28,'cornerZeros')
                add(data+28,data+32,'cornerWordUnknown')
                add(data+32,data+64,'cornerContactXY')
                add(data+64,q,'cornerTailUnknown')
            else:
                add(data+18,data+20,'pointWordUnknown')
                add(data+20,data+22,'useCount')
                add(data+22,q-42,'pointHandlesUnknown')
                add(q-42,q-40,'centreCount')
                add(q-40,q,'pointTailUnknown')
        p=points[-1][2]
        add(p,p+2,'lineCount')
        add(p+2,lines[0][1],'lineHeaderUnknown')
        p=lines[-1][2]
        add(p,p+6,'zeroBridge')
        add(p+6,p+8,'arcCount')
        add(p+8,arcs[0][1],'arcHeaderUnknown')
        for index,items in enumerate((lines,arcs)):
            for _,p,q,data,flag in items:
                add(p,flag,'segmentAttributesUnknown')
                add(flag,flag+4,'flags')
                add(flag+4,data,'segmentScaleTailUnknown')
                add(data,data+4,'endpointSlots')
                if p in long:
                    add(data+4,data+8,'minusTwo')
                    add(data+8,data+12,'zero')
                    add(data+12,data+20,'sentinel')
                    add(data+20,q,'segmentTailUnknown')
                    continue
                add(data+4,data+8,'segmentWordUnknown')
                add(data+8,data+16,'sentinel')
                add(data+16,q,'segmentTailUnknown')
                if index==1:
                    add(q,q+2,'centreSlot')
                    add(q+2,q+18,'arcMinusTwo')
                    add(q+18,q+20,'arcWordUnknown')
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP470/counts.json').read_text())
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
