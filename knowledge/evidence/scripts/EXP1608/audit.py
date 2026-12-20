"""Join only source-pinned ellipse and cylinder identities."""
from collections import Counter
import json,lzma,sys

raw=json.load(lzma.open(sys.argv[1],'rt'))
ellipse=json.load(lzma.open(sys.argv[2],'rt'))
src={(r['h'],r['config'],r['edge']):r for r in ellipse}
assert len(src)==len(ellipse)
out={}
for g in ('original','net'):
    r=[x for x in raw if x['group']==g]
    joined=[]
    for f in r:
        for edge in f['ellipse']:
            q=src.get((f['h'],f['config'],edge['id']))
            if not q: continue
            assert q['group']==g and q['code']==f['code'] and not q['literalEqualRadii']
            for s in q.get('testedOwnedSupports',[]):
                if s['kind']=='CYLINDER' and not s['exactWholeEllipse']:
                    assert any(not b for b in s['coefficientZeros'])
                    joined.append((f,q,s))
    out[g]=dict(ellipseFiles=sum(bool(x['ellipse']) for x in r),ellipseEdges=sum(len(x['ellipse']) for x in r),
        sweptFiles=sum(bool(x['swept']) for x in r),sweptFaces=Counter(p['status'] for x in r for p in x['swept']),
        exactSweepSidesWithRationalBasis=sum(p.get('hasRational',False) and p['status']=='exact literal four-boundary agreement' for x in r for p in x['swept']),
        exactSweepSidesAllInFile=[(x['h'],x['config']) for x in r if x['allSweptExact']],
        distinctContraryCylinderFiles=len({x['h'] for x,_,_ in joined}),
        distinctContraryCylinderEdges=len({(x['h'],q['edge']) for x,q,_ in joined}),
        contraryCylinderIncidences=len(joined),
        similarOldSolids=[dict(h=x['h'],edge=q['edge'],face=s['face'],bound=s['maximumWholeEllipseMissBoundsMetresTimes1e27'])
             for x,q,s in joined if x['h'][:8] in ('1c9e2d95','eeb0d04f')])
print(json.dumps(out,sort_keys=True,separators=(',',':')))
