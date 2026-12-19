"""Place checked source axes, points and local recalculation translations."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def main(proof,out):
    raw=lzma.decompress(proof.read_bytes()) if proof.suffix=='.xz' else proof.read_bytes()
    groups=defaultdict(list)
    counts=Counter()
    for q in json.loads(raw)['rows']:
        h,i,p,z=(q[k] for k in ('file','stream','at','frame'))
        assert p==z-125 and q['left']<=p and q['marker'] and not q['basisShifts']
        R=[(z-51,z-27,'displayBasis.firstUnitAxis',('outside',)),
           (z-27,z-3,'displayBasis.secondUnitAxis',('outside',)),
           (z-3,z,'displayBasis.markerUnknown',('outside',))]
        scalar=q['matchesLength'] or q['firstProjection'] or q['secondProjection']
        if q['coplanar'] and (scalar or (q['origin'] and q['coincident'])):
            assert not q['pointShifts']
            R.extend(((p,p+24,'displayPrefix.firstLocalFrameSourcePoint',('outside',)),
                      (p+24,p+48,'displayPrefix.secondLocalFrameSourcePoint',('outside',))))
        if q['coplanar'] and q['origin']:
            R.append((z+72,z+96,'displayPrefix.archivedLocalTranslation',('displayPrefix.followingTripleUnknown',)))
        for a,b,k,prior in R:
            counts[k]+=b-a
            groups[h,i].append((a,b,k,prior))
    data=dict(rows=[[h,i,sorted(r)] for (h,i),r in sorted(groups.items())],counts=counts)
    out.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
