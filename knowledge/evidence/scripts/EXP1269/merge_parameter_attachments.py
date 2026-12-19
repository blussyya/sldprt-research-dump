"""Place anchor triples only where their typed dimension checks pass."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def public(path):
    return json.loads(lzma.decompress(path.read_bytes()))['rows']


def main(units,angles,dest):
    wanted=defaultdict(list)
    angle=public(angles)
    linear=public(units)
    for r in linear:
        if r['pmi']!=['Linear'] or not (r['sameScalarLength'] and r['coplanar']):
            continue
        p,i,h=r['at'],r['stream'],r['file']
        wanted[h[:8],i,None].append((p,p+48,'parameterAttachment.linearWorldPointsF64',1269,('outside',)))
    for r in angle:
        if not r['admitted']:
            continue
        p,i,h=r['at'],r['stream'],r['file']
        wanted[h[:8],i,None].extend([
            (p,p+48,'parameterAttachment.angleLegPointsF64',1269,('outside',)),
            (p+48,p+72,'parameterAttachment.angleVertexF64',1269,('outside',)),
        ])
    proposed=sum(z-a for q in wanted.values() for a,z,*_ in q)
    base={(h,i):p for h,i,p in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):p for h,i,j,p in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1269]
    counts=json.loads((BASE/'EXP1268'/'counts.json').read_text())
    adds,kept=Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            q=wanted.pop(key,None)
            if not q:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            whole=base.pop((h,i))
            for stage in prior:
                if patch:=stage.pop(key,None):
                    whole=merge(whole,patch,size)
            patch=plan(whole,sorted(q),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,label,_,old in patch:
                assert old=='outside'
                adds[label]+=z-a
    assert not wanted and not base and not any(prior)
    total=sum(adds.values())
    assert total+sum(sum(q.values()) for q in kept.values())==proposed
    counts.update(newExtractedBytes=total,refinedExtractedBytes=0,explicitUnknownChange=0,
                  byLabel=adds,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)),proposedExtractedBytes=proposed)
    counts['remainingBytes']['extracted']-=total
    counts['remainingResolvedFeatures']-=total
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
