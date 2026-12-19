"""Keep the checked prelude through the repeated face-plane tag."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def main(geometry,prelude,dest):
    points={(r['file'],r['stream'],r['tag']):r for r in load(geometry)['rows']}
    proposal=defaultdict(list)
    counts=Counter()
    for t in load(prelude)['rows']:
        h,i,r,p,z=(t[k] for k in ('file','stream','releaseAt','point','tag'))
        row=points.pop((h,i,z))
        assert row['point']==p and row['gapStart']==t['gapStart']
        assert row['localError']<=1e-9 and row['inverseError']<=1e-9 and not any(row['alternateControls'])
        earlier=t['earlierString']
        a=r if earlier is None else earlier
        assert row['gapStart']<=a<=r and r+78<p-24 and p+28<z
        fields=[]
        if earlier is not None:
            assert earlier+41==r
            fields.extend(((earlier,earlier+4,'earlierEmptyCString'),(earlier+4,r,'beforeReleaseUnknown')))
        fields.extend(((r,r+4,'savedRelease'),(r+4,r+12,'releaseZerosUnknown'),
                       (r+12,r+18,'beforeCStringUnknown'),(r+18,r+22,'releaseEmptyCString'),
                       (r+22,r+28,'beforeSentinelsUnknown'),(r+28,r+36,'sentinelsUnknown'),
                       (r+36,r+40,'negativeUnitF32Unknown'),(r+40,r+64,'beforeClockMarkerUnknown'),
                       (r+64,r+68,'clockMarkerUnknown'),(r+68,r+76,'wordPairUnknown'),
                       (r+76,p-24,'interveningUnknown'),(p-24,p,'beforeCornerZerosUnknown'),
                       (p,p+24,'partSpaceMinXMaxYCorner'),(p+24,p+28,'terminalFourUnknown'),
                       (p+28,z,'terminalZerosUnknown')))
        cursor=a
        for lo,hi,name in fields:
            assert lo==cursor<hi
            label='facePlaneBoxPrelude.'+name
            proposal[h,i].append((lo,hi,label))
            counts[label]+=hi-lo
            cursor=hi
        assert cursor==z
    assert not points
    out=[]
    for (h,i),ranges in sorted(proposal.items()):
        r=sorted(ranges)
        assert all(a[1]<=b[0] for a,b in zip(r,r[1:]))
        out.append((h,i,r))
    dest.write_text(json.dumps(dict(counts=counts,rows=out),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(v for k,v in counts.items() if k.endswith('Unknown')),len(out))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
