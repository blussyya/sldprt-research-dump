"""Add checked Definition settings and configuration table fields."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def main(source,dest):
    report=json.loads(lzma.decompress(source.read_bytes()))
    wanted=defaultdict(list)
    for name,types in (('outside',('outside',)),('refinements',('definition.environmentBodyUnknown',))):
        for h,i,c,a,z,r in report[name]:
            assert all(a<=x<y<=z for x,y,k in r)
            wanted[h[:8],i,None].extend((x,y,k,1279,types) for x,y,k in r)
    base={(h,i):p for h,i,p in read(186,'ledger') if (h,i,None) in wanted}
    earlier=[{(h,i,j):p for h,i,j,p in checked(n,'delta') if (h,i,j) in wanted}
             for n in ATLAS_DELTAS if n!=1279]
    counts=json.loads((BASE/'EXP1277'/'counts.json').read_text())
    adds,refined,conflicts=Counter(),Counter(),defaultdict(Counter)
    delta=[]
    changed=0
    for sha,(_,_,_,_,streams) in read(186,'atlas').items():
        h=sha[:8]
        for i,(kind,n,_) in enumerate(streams):
            key=h,i,None
            offsets=wanted.pop(key,None)
            if not offsets:
                continue
            assert kind=='Definition'
            parent=base.pop((h,i))
            for layer in earlier:
                if q:=layer.pop(key,None):
                    parent=merge(parent,q,n)
            patch=plan(parent,sorted(offsets),conflicts)
            if patch:
                delta.append([*key,patch])
            for a,z,k,_,old in patch:
                (adds if old=='outside' else refined)[k]+=z-a
                changed+=(z-a)*(int(labelled_unknown(k))-int(labelled_unknown(old)))
    assert not wanted and not base and not any(earlier)
    n=sum(adds.values())
    combined=n+sum(refined.values())+sum(sum(x.values()) for x in conflicts.values())
    assert combined==sum(report['outsideLabels'].values())+sum(report['refinedLabels'].values())
    counts.update(newExtractedBytes=n,proposedExtractedBytes=sum(report['outsideLabels'].values()),
                  refinedExtractedBytes=sum(refined.values()),explicitUnknownChange=changed,
                  byLabel=adds,refinedByLabel=refined,affectedStreams=len(delta),conflicts=conflicts,
                  deltaSHA256=write(dest,sorted(delta)))
    counts['extractedExplicitUnknown']+=changed
    counts['remainingBytes']['extracted']-=n
    counts['remainingDefinition']-=n
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
