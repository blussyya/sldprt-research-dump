"""EXP-549. Map the frames before directly stored topology names."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,547)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def targets(source):
    out=defaultdict(set)
    for d,i,c,a,p,end,w,match,owner,native_cert in json.loads(lzma.decompress(source.read_bytes())):
        assert p-a==w and p<end
        dest=out[d,i,None]

        def add(x,y,label):
            assert a<=x<y<=p
            dest.add((x,y,'namingFrame.'+label,548,('outside',)))

        if w==20:
            add(a,a+8,'scalarF64Unknown')
            add(a+8,a+12,'flagUnknown')
            add(a+12,a+16,'bodyLabel')
        else:
            assert match and w in (22,30)
            add(a,a+2,'prefixU16Unknown')
            add(a+2,a+6,'firstU32Unknown')
            add(a+6,a+10,'secondU32Unknown')
            if w==22:
                add(a+10,a+14,'zeroWord')
            else:
                add(a+10,a+14,'oneWord')
                add(a+14,a+18,'signedSentinel')
                add(a+18,a+22,'selectorUnknown')
            add(p-8,p-4,'copiedFaceId')
        add(p-4,p,'zeroWord')
    return out


def main(source,out):
    wanted=targets(source)
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is None}
            for n in ATLAS_DELTAS]
    prev=json.loads((BASE/'EXP547/counts.json').read_text())
    left=Counter(prev['remainingBytes'])
    unknown=prev['extractedExplicitUnknown']
    added,conflicts,edits=Counter(),defaultdict(Counter),[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        d=d[:8]
        for i,(kind,n,_) in enumerate(streams):
            key=d,i,None
            if not (props:=wanted.pop(key,[])):
                continue
            assert kind=='DisplayLists'
            rows=ledger[d,i]
            for delta in deltas:
                if patch:=delta.get(key):
                    rows=merge(rows,patch,n)
            clip=plan(rows,props,conflicts)
            if clip:
                edits.append([*key,clip])
            for p,q,label,_,before in clip:
                assert before=='outside'
                left['extracted']-=q-p
                added[label]+=q-p
                unknown+=(q-p)*labelled_unknown(label)
    assert not wanted
    edits.sort(key=lambda e:e[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),byLabel=added,conflicts=conflicts,
                          newExtractedBytes=sum(added.values()),remainingBytes=left,
                          extractedExplicitUnknown=unknown,expandedExplicitUnknown=prev['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prev['remainingResolvedFeatures']),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
