"""Separate exact literal trims from full-domain support checks."""
from collections import Counter
from fractions import Fraction as F
import json
import lzma
from math import isqrt
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert len(P)==len({(a['h'],a['config'],a['edge']) for a in P})==3786

def largest_distance_zm(a):
    w=max((F(*z) for z in a if z is not None),default=F(0))*10**42
    x=isqrt(w.numerator//w.denominator)
    return x if x*x==w else x+1

def good(a):
    return all(a is not None and a[0]==0 for a in a)

out={}
for group in ('original','net'):
    rows=[r for r in P if r['group']==group]
    q={'status':Counter(r.get('interval',r['status']) for r in rows)}
    for k in ('explicit stored trim','whole basis domain only'):
        a=[r for r in rows if r.get('interval')==k]
        positive=[r for r in a if any(f.get('exact') for f in r['finiteIdentitySupports'])]
        vv=[r for r in a if good(r['edgeVertexDistanceSquared'])]
        both=[r for r in positive if good(r['edgeVertexDistanceSquared'])]
        q[k]={'edges':len(a),'parts':len({r['h'] for r in a}),'spanCount':sum(r['spanCount'] for r in a),
              'clippedSpanCount':sum(r['clippedSpanCount'] for r in a),
              'checkedPlaneCylinderIncidences':Counter(f"{f['type']} exact={f['exact']}" for r in a for f in r['finiteIdentitySupports'] if 'exact' in f),
              'partialSupportOnly':sum(0<f.get('positiveSpans',0)<r['spanCount'] for r in a for f in r['finiteIdentitySupports']),
              'positiveSupportEdges':len(positive),'exactOrderedVertexPairEdges':len(vv),
              'exactReversedVertexPairEdges':sum(good(r['oppositeOrderDistanceSquared']) for r in a),
              'supportPlusExactOrderedVertexPair':len(both),'bothWithRationalBasis':sum(r['rational'] for r in both),
              'supportButVertexMismatchMaxZm':largest_distance_zm(z for r in positive if r not in both for z in r['edgeVertexDistanceSquared'])}
        if k=='explicit stored trim':
            q[k]['exactWrapperPointPairs']=sum(good(r['wrapperPointDistanceSquared']) for r in a)
            q[k]['TrimSupportPositiveIdentities']=[
                {z:r[z] for z in ('h','config','edge','basis','wrapper','rational','spanCount','clippedSpanCount','edgeVertexDistanceSquared','wrapperPointDistanceSquared')}
                for r in positive]
    out[group]=q
print(json.dumps(out,sort_keys=True,indent=1))
