"""Propose only the original gap before the already mapped parameter block."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

def main(source, dest):
    raw=source.read_bytes()
    proof=json.loads(lzma.decompress(raw) if source.suffix=='.xz' else raw)
    assert proof['counts']['candidates']==len(proof['rows']) and not proof['missed']
    ranges=defaultdict(list)
    counts=Counter()
    for r in proof['rows']:
        a,p,v,q,z=(r[k] for k in ('start','body','releaseAt','first','leadEnd'))
        assert r['gapStart']<=a<p<=v<q<z and q==p+142 and v==q-95
        n=r['viewCount']
        assert n==len(r['viewMatches']) and r['handle']==p+552+4*n
        assert p+155+4*n==z-63
        tag='literalDisplayClass' if r['literal'] else 'shortDisplayClassTag'
        fields=[(a,p,tag),(p,v,'beforeReleaseUnknown'),(v,v+4,'savedRelease'),
                (v+4,v+8,'zeroU32Unknown'),(v+8,v+12,'flagsUnknown'),
                (v+12,q,'beforeUnitF64Unknown'),(q,q+8,'unitF64Unknown'),
                (q+8,q+9,'zeroByteUnknown'),(p+151,p+155,'viewCount')]
        for j,matched in enumerate(r['viewMatches']):
            x=p+155+4*j
            fields.append((x,x+4,'viewId' if matched else 'viewWordUnknown'))
        fields.extend(((z-63,z-44,'zeroSpanUnknown'),(z-44,z-36,'negativeUnitF64Unknown'),
                        (z-36,z,'followingWordsUnknown')))
        cursor=a
        for lo,hi,name in fields:
            assert lo==cursor<hi
            label='displayBeforeParameter.'+name
            ranges[r['file'],r['stream']].append((lo,hi,label))
            counts[label]+=hi-lo
            cursor=hi
        assert cursor==z
    out=[]
    for (h,i),rows in sorted(ranges.items()):
        seq=sorted(rows)
        assert all(x[1]<=y[0] for x,y in zip(seq,seq[1:]))
        out.append((h,i,seq))
    dest.write_text(json.dumps(dict(counts=counts,rows=out),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(v for k,v in counts.items() if k.endswith('Unknown')),len(out))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
