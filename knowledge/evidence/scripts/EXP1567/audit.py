"""Count held-out scopes independently of the FACE3548 control."""
from collections import Counter
from fractions import Fraction as F
import json
import lzma
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert len(P)==len({(p['h'],p['config'],p['edge']) for p in P})==444
assert {p['group'] for p in P}=={'original'}
out={'scope':Counter(p.get('scope',p['status']) for p in P)}
for axis in ('v','u'):
    for known in (False,True):
        A=[(p,c)for p in P if p.get('knownFACE3548')==known for c in p.get('checks',[])if c['axis']==axis]
        R=[(p,c)for p,c in A if c['result']=='exact continuous section']
        Ff=[(p,c)for p,c in A if c['result']=='root interval is not globally bracketed']
        assert all(any(z['negativeWitness'] is not None and F(*z['negativeWitness'][1])<0 for z in c['bracketRefusals'])for p,c in Ff)
        assert all(0<F(*c['signedDenominatorBounds'][0])<=F(*c['signedDenominatorBounds'][1]) for p,c in R)
        assert all(c['implicitNonrationalWeight']==1 for p,c in R)
        out[f"{axis}-linear {'FACE3548' if known else 'held-out'}"]={
            'admitted':len(A),'parts':len({p['h'] for p,c in A}),'exactParts':len({p['h'] for p,c in R}),
            'classes':Counter(c['boundaryClass'] for p,c in R),'freeSpans':sum(c['freeSpans']for p,c in R),
            'witnessedOutsideAtSomeFreeParameter':len(Ff),
            'endpointResults':Counter(x['result']for _,c in R for x in c['vertices']),
            'limitResults':Counter(x['result']for _,c in R for x in c['limits']),
            'orderedExactEdges':sum(c['orderedExactVertexAnchors'] is True for _,c in R),
            'orderedExactLimits':[dict(h=p['h'],edge=p['edge']) for p,c in R if c['orderedExactLimitAnchors'] is True]}
assert out['v-linear FACE3548']['classes']=={'lower boundary':7,'upper boundary':4}
assert out['v-linear held-out']['classes']=={'strict interior':1,'upper boundary':7}
assert out['u-linear held-out']['classes']=={'strict interior':12,'lower boundary':6}
assert sum(q.get('orderedExactEdges',0) for q in out.values())==0
print(json.dumps(out,sort_keys=True,indent=1))
