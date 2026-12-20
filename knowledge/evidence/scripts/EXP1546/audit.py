"""Audit scope, exact plane anchors and interval error comparisons."""
from collections import Counter
import json
import lzma
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert len(P)==len({(r['h'],r['config'],r['edge']) for r in P})==255
assert len({r['h'] for r in P})==7
assert all(p['group']=='original' and p['rawAxisXDotSign'] in (-1,1) for p in P)
out={'scope':len(P),'parts':len({r['h'] for r in P}),'saveCodes':sorted({r['code'] for r in P})}
for k in ('wrapperClosest','vertexClosest'):
    out[k]=Counter(p[k] or 'vertexless' for p in P)
for k in ('wrapperErrors','vertexErrors'):
    data={}
    for name in P[0][k]:
        rr=[z for p in P if p[k] is not None for z in p[k][name]]
        assert all(0<lo<=hi for lo,hi in rr)
        data[name]={'points':len(rr),'lower':min(z[0] for z in rr),'upper':max(z[1] for z in rr)}
    out[k]=data
planes=[(p,r) for p in P for r in p['faces'] if r['ownerSurface']=='PLANE']
out['planes']={'incidences':len(planes),'parallelRawAxis':sum(r['parallelRawAxis'] for p,r in planes),
               'parallelRetainedXNormal':sum(r['parallelRetainedXNormal'] for p,r in planes)}
anchored=[(p,r) for p,r in planes if r['parallelRawAxis'] and r['centerExactlyInPlane']]
assert len(anchored)==3 and all(not any(z) for _,r in anchored for z in (r['wrapperPointsInPlane'],r['verticesInPlane']))
assert all(not f['curveOverride'] and f['coupledPCurveCount']==f['otherCoupledPCurveCount']==0 for r in P for f in r['faces'])
out['planes']['anchored']=[{'h':p['h'],'edge':p['edge'],'face':r['face'],
                            'wrapperPlaneDistance':r['wrapperPlaneDistance'],
                            'vertexPlaneDistance':r['vertexPlaneDistance']} for p,r in anchored]
out['unit']='1e-42 m except the normal-change comparison'
print(json.dumps(out,sort_keys=True,indent=1))
