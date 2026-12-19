"""Select the fields proved by the independently found older dimension frames."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def main(proof,out):
    data=json.loads(lzma.decompress(proof.read_bytes())if proof.suffix=='.xz'else proof.read_bytes())
    ranges=defaultdict(list)
    counts=Counter()
    for h,i,c,node,S,F,tail,typed,existing,origin,distance,projection in data['rows']:
        if existing:
            continue
        assert c in (7000,8000,9000) and S==node+4 and F==S+154
        R=[
            (S,S+8,'lengthScalar' if distance or any(projection) else 'parameterScalarUnknown'),
            (F-125,F-77,'coplanarPointPairMetres'),
            (F-51,F-27,'firstUnitAxis'),
            (F-27,F-3,'secondUnitAxis'),
            (F-3,F,'beforeFrameMarkerUnknown'),
            (F,F+72,'orthonormalFrame'),
            (F+72,F+96,'frameTranslationMetres'),
            (F+96,F+104,'frameOneScalarUnknown'),
        ]
        for a,z,k in R:
            ranges[h,i].append((a,z,'oldWideDimension.'+k))
            counts['oldWideDimension.'+k]+=z-a
    rows=[(h,i,sorted(rr))for (h,i),rr in sorted(ranges.items())]
    assert all(a[1]<=z[0]for _,_,rr in rows for a,z in zip(rr,rr[1:]))
    out.write_text(json.dumps(dict(byLabel=counts,proposals=rows),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
