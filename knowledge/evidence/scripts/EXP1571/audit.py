"""Check exact local-domain bookkeeping before counting finite subset refusals."""
from collections import Counter
from fractions import Fraction as F
import json
import lzma
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert len(P)==len({(p['h'],p['config'],p['edge'])for p in P})==27
out={'scope':Counter((p['rootAxis']+': '+p['result'])for p in P),'components':0,'isolatedPoints':0,
     'actualEdgePoints':Counter(),'limitPoints':Counter(),'edgeFiniteSubset':Counter(),'limitFiniteSubset':Counter()}
for p in P:
    nodes,spans=p['events'],p['eventsOpenAdjacentAdmitted']
    assert len(nodes)==len(spans)+1==len(p['openSegmentGuards'])+1
    assert 0<F(*p['strictPositiveSignedDenominatorHull'][0])
    for a,b,m in zip(nodes,nodes[1:],p['openSegmentGuards'],strict=False):
        assert F(*a['nativeParameterBounds'][1])<=F(*m['nativeSample'])<=F(*b['nativeParameterBounds'][0])
    assert [min(g['outerSigns'])>=0 for g in p['openSegmentGuards']]==spans
    assert all((min(x['outerSigns'])>=0)==x['inDomain'] for x in nodes)
    assert all(not y or (x['inDomain']and z['inDomain'])for x,y,z in zip(nodes,spans,nodes[1:]))
    covered=set()
    for j,(a,b)in enumerate(p['connectedComponents']):
        assert a<=b and all(spans[a:b])
        assert all(nodes[i]['component']==j for i in range(a,b+1))
        covered.update(range(a,b+1))
        if a==b:out['isolatedPoints']+=1
        else:out['components']+=1
    assert covered=={i for i,z in enumerate(nodes)if z['inDomain']}
    for k in ('actualEdgePoints','limitPoints'):
        out[k].update(a['status'] for a in p[k])
        assert all(i in covered for a in p[k] for i in a['eventIndices'])
    for k in ('edgeFiniteSubset','limitFiniteSubset'):out[k][p[k]]+=1
assert out['components']==11
assert out['edgeFiniteSubset']==out['limitFiniteSubset']=={'no unique exact endpoint pair':27}
print(json.dumps(out,sort_keys=True,indent=1))
