"""Keep only counted groups with a checked next feature node."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

def main(source,dest):
    raw=source.read_bytes()
    proof=json.loads(lzma.decompress(raw) if source.suffix=='.xz' else raw)
    counts=Counter()
    ranges=defaultdict(list)
    for r in proof['rows']:
        if r['expected']!=r['observed']:
            continue
        z=r['inner']
        p=r['string']
        base=z-69 if p is None else p
        assert r['gapStart']<=base<z<r['stop']
        fields=[]
        if p is not None:
            fields.append((p,p+4,'emptyCString'))
            if r['release'] is not None:
                assert p+4<z-142<z-138<z-69
                fields.extend(((p+4,z-142,'prefixToReleaseUnknown'),(z-142,z-138,'savedRelease'),
                               (z-138,z-69,'releaseTailUnknown')))
            else:
                fields.append((p+4,z-69,'stringToCountsUnknown'))
        fields.extend(((z-69,z-43,'beforeHalfPairUnknown'),(z-43,z-27,'halfPairF64Unknown'),
                       (z-27,z-6,'tailWordsUnknown'),(z-6,z-2,'sameOuterTagComponentCount'),(z-2,z,'outerClassTag')))
        cursor=base
        for a,b,name in fields:
            assert a==cursor<b
            label='displayTopologyGroup.'+name
            ranges[r['file'],r['stream']].append((a,b,label))
            counts[label]+=b-a
            cursor=b
        assert cursor==z
    out=[]
    for (h,i),rows in sorted(ranges.items()):
        seq=sorted(rows)
        assert all(a[1]<=b[0] for a,b in zip(seq,seq[1:]))
        out.append((h,i,seq))
    dest.write_text(json.dumps(dict(counts=counts,rows=out),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(v for k,v in counts.items() if k.endswith('Unknown')),len(out))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
