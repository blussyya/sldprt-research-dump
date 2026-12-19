"""Propose only the new span through each last checked marker."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

def main(proof, current, out):
    data = json.loads(lzma.decompress(proof.read_bytes()) if proof.suffix == '.xz' else proof.read_bytes())
    prior = json.loads(lzma.decompress(current.read_bytes()) if current.suffix == '.xz' else current.read_bytes())
    already = defaultdict(list)
    for r in prior['rows']:
        already[r['file'],r['stream']].append((r['a'],r['p']+(184 if r['tail'] else 128)))
    ranges = defaultdict(list)
    counts = Counter()
    for r in data['rows']:
        x, p, a, z = (r[k] for k in ('a','p','gapStart','z'))
        key = (r['file'],r['stream'])
        first, neg, mark = (p-r[k] for k in ('u','v','w'))
        terminal = p+(184 if r['tail'] else 128)
        assert a<=x and terminal<=z and x+95==first
        assert not any(x<q and t<terminal for t,q in already[key])
        rows = [
            (x,x+4,'savedRelease'),
            (x+4,x+8,'zeroU32Unknown'),
            (x+8,x+12,'flagU32Unknown'),
            (x+12,x+48,'zeroWordsUnknown'),
            (x+48,first,'preValueBytesUnknown'),
            (first,first+8,'preOneF64Unknown'),
            (neg,neg+8,'negativeOneF64Unknown'),
            (mark,mark+12,'preMarkerUnknown'),
            (p,p+4,'emptyCString'),
            (p+4,p+28,'threeF64Unknown'),
            (p+62,p+70,'oneF64Unknown'),
            (p+120,p+128,'oneF64Unknown'),
        ]
        if r['tail']:
            rows.append((p+176,p+184,'tailPairUnknown'))
        cursor = x
        for lo, hi, name in rows:
            if cursor < lo:
                ranges[key].append((cursor,lo,'parameterRelease.interveningUnknown'))
                counts['parameterRelease.interveningUnknown'] += lo-cursor
            elif cursor > lo:
                raise ValueError('overlapping proposed markers')
            ranges[key].append((lo,hi,'parameterRelease.'+name))
            counts['parameterRelease.'+name] += hi-lo
            cursor = hi
        assert cursor == terminal
    proposed = []
    for (h,i), rows in sorted(ranges.items()):
        seq = sorted(rows)
        assert all(a[1]<=z[0] for a,z in zip(seq,seq[1:]))
        proposed.append((h,i,seq))
    out.write_text(json.dumps(dict(counts=counts,rows=proposed),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(v for k,v in counts.items() if k.endswith('Unknown')),len(proposed))

if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
