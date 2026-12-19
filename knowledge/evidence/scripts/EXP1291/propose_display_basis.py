"""Place the checked two-axis records before the parameter display frame."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def main(proof,out):
    data=json.loads(lzma.decompress(proof.read_bytes()) if proof.suffix=='.xz' else proof.read_bytes())
    ranges=defaultdict(list)
    labels=Counter()
    for h,i,c,a,z,n,axes,noncardinal,point in data['rows']:
        if axes is None:
            continue
        normal,same,marker,shift=axes
        assert normal and not shift and a<=z-51
        R=[(z-51,z-27,'displayBasis.firstUnitAxis'),(z-27,z-3,'displayBasis.secondUnitAxis')]
        if marker:
            R.append((z-3,z,'displayBasis.markerUnknown'))
        for x,y,k in R:
            ranges[h,i].append((x,y,k))
            labels[k]+=y-x
    out.write_text(json.dumps(dict(proposals=[(h,i,sorted(v))for (h,i),v in sorted(ranges.items())],
                                   byLabel=labels,added=sum(labels.values()),
                                   unknown=sum(v for k,v in labels.items()if k.endswith('Unknown'))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(labels,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
