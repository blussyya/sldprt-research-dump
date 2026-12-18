"""EXP-960. Compare two deviation factors using measured native body boxes."""
from collections import defaultdict, Counter
from math import cos, pi
from pathlib import Path
import json
import lzma
import sys

A,B=(json.loads(lzma.decompress(Path(p).read_bytes()) if p.endswith(".xz") else Path(p).read_text()) for p in sys.argv[1:])
lookup={(r['file'],r['body']):r for r in B if 'occtDiagonal' in r}
assert len(lookup)==len(B)
proof={}
measures=[]
for q in A:
    hit=lookup[q['file'],q['body']]
    if q['box']['bounded']:
        measures.append(abs(q['box']['diagonal']-hit['occtDiagonal']))
for scale in (0.05,0.025):
    words=defaultdict(list)
    for q in A:
        diag=lookup[q['file'],q['body']]['occtDiagonal']
        n=q['sectors']
        lo,hi=(q['radius']*(1-cos(pi/j)) for j in (n,n-1))
        candidates=[j for j in range(1,106) if lo<=scale*diag/(6+1.6*j)<hi]
        words[q['file']].append(dict(body=q['body'],face=q['face'],sectors=n,
              diagMetres=diag,relativeInterval=[lo/diag,hi/diag],quality=candidates))
    common={h:sorted(set.intersection(*(set(r['quality']) for r in Q))) for h,Q in words.items()}
    proof[str(scale)]=dict(faces=sum(len(Q) for Q in words.values()),parts=len(words),
             facesWithSetting=sum(bool(r['quality']) for Q in words.values() for r in Q),
             partsWithSharedSetting=sum(map(bool,common.values())),
             globalSetting=sorted(set.intersection(*(set(Q) for Q in common.values()))),
             sharedCounts=dict(Counter(v for q in common.values() for v in q)),
             perFace=words,perPart=common)
print(json.dumps(dict(boxesRead=len(lookup),analyticFaceComparisons=len(measures),
                      maxAnalyticDiagonalError=max(measures),maxExportFit=max(q['fit'] for q in B),
                      checks=proof),indent=2,sort_keys=True))
