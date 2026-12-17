"""EXP-541. Map the framing around the compressed display bounds."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,539)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def main(source,out):
    wanted=defaultdict(list)
    for d,i,j,code,h,p,q,fx,a,t in json.loads(lzma.decompress(source.read_bytes())):
        proposed=wanted[d,i,j]
        def add(x,y,k):
            assert x<y
            proposed.append((x,y,'expandedBounds.'+k,540,('outside',)))
        assert p-h==12
        add(h,h+4,'zeroWord')
        add(h+4,h+8,'beforeBoundsFlagUnknown')
        add(h+8,p,'oneWord')
        if fx:
            assert fx in ('sphereDiameter','scalarMinusOne')
            assert a==q+8
            add(q,a,fx+'F64')
        if t is not None:
            assert t-a==40
            add(a,a+4,'variantFlagUnknown')
            add(a+4,a+8,'oneWord')
            add(a+8,a+12,'wordUnknown')
            add(a+12,a+16,'flag12Unknown')
            add(a+16,a+20,'flag16Unknown')
            add(a+20,a+36,'fourWordsUnknown')
            add(a+36,t,'oneWord')

    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is not None}
            for n in ATLAS_DELTAS]
    before=json.loads((BASE/'EXP539/counts.json').read_text())
    left=Counter(before['remainingBytes'])
    unknown=before['expandedExplicitUnknown']
    counts,conflict,result=Counter(),defaultdict(Counter),[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,_,parts) in enumerate(streams):
            for j,p in enumerate(parts):
                key=d[:8],i,j
                if not (updates:=wanted.pop(key,[])):
                    continue
                assert kind in ('DisplayLists__Zip','DisplayLists__ZLB')
                size=p[4]
                old=p[-1]
                for delta in deltas:
                    if patch:=delta.get(key):
                        old=merge(old,patch,size)
                edits=plan(old,updates,conflict)
                if not edits:
                    continue
                result.append([*key,edits])
                for a,z,label,_,old in edits:
                    assert old=='outside'
                    counts[label]+=z-a
                    left['expanded']-=z-a
                    unknown+=(z-a)*labelled_unknown(label)
    assert not wanted
    result.sort(key=lambda r:r[:3])
    print(json.dumps(dict(deltaSHA256=write(out,result),newExpandedBytes=sum(counts.values()),
                          addedByLabel=counts,conflicts=conflict,remainingBytes=left,
                          expandedExplicitUnknown=unknown,
                          extractedExplicitUnknown=before['extractedExplicitUnknown'],
                          remainingResolvedFeatures=before['remainingResolvedFeatures']),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
