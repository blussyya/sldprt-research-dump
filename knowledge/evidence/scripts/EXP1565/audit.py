"""Summarize exact v-boundary sections and separate source-point exclusions."""
from collections import Counter
from fractions import Fraction as F
import json
import lzma
import sys

Q=json.load(lzma.open(sys.argv[1],'rt'))
R=Q['rows']
assert Q['face']==3548 and len(R)==11
out={'edges':len(R),'pieces':sum(r['uPieces'] for r in R),'joins':sum(r['joinedKnots'] for r in R),
     'boundaries':Counter(r['vBoundary'] for r in R),'rawChartCount':sum(r['rawChartCount'] for r in R)}
for k in ['edgeEndpoints','LPoints']:
    a=[z for r in R for z in r[k]]
    assert len(a)==22 and all(len(y['gcdDegrees']) and set(y['gcdDegrees'])=={0} for y in a)
    out[k]={'constantGCDOnEverySpan':len(a),'offThePlane':sum(not z['onPlaneExactly'] for z in a)}
for r in R:
    assert not r['exactFiniteTrimAccepted'] and r['joinedKnots']==r['uPieces']-1
    assert r['rootVRange']==[[r['vBoundary'],1]]*2
    a,b=map(lambda x:F(*x),r['normalNumeratorDerivativeHull'])
    assert min(r['rootSlopeSign']*a,r['rootSlopeSign']*b)>0
S=[r['coordinateInversion'] for r in R if r['coordinateInversion'] is not None]
out['globallyMonotoneCoordinateEdges']=len(S)
out['edgeDirectionChecks']=Counter(str(r['edgeDirectionCheck']) for r in S)
out['limitDirectionChecks']=Counter(str(r['limitDirectionCheck']) for r in S)
out['chartSteps']=Counter(str(k) for r in S for k in r['chartDirections'])
for k in ('edgeProxies','limitProxies','chart'):
    c=[q for r in S for q in r[k]]
    z=[q['displacementZm'] for q in c if q is not None]
    out[k]={'inDomain':len(z),'outside':len(c)-len(z),'upperBoundMaxZm':max(q[1]for q in z)}
print(json.dumps(out,sort_keys=True,indent=1))
