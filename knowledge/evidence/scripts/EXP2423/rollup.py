from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

S=Path(sys.argv[1])
if len(sys.argv)==2:
    P,T,H=[S/f'EXP{i}/proof.json' for i in (2419,2422,2420)]
else:
    P,T,H=map(Path,sys.argv[2:])
paths=[S/'EXP2413/proof.json',P,H,T]
read=lambda x:json.loads(x.read_bytes())
one,two,three,four=map(read,paths)
r0={(r['h'],r['edge']):r for r in one['rows'] if r['sameRawAffinePlane']}
r1={(r['h'],r['edge']):r for r in two['rows']}
r2={(r['h'],r['edge']):r for r in three['rows']}
r3={(r['h'],r['edge']):r for r in four['rows']}
exclude=lambda v:v[0]>0 or v[1]<0
assert len(r0)==66 and len(r1)==42 and len(r2)==len(r3)==22
cases=[]; counts=[Counter(),Counter()]
for k,a in sorted(r0.items()):
    if any(x['ellipsePlane']['cellExcludes'] for x in a['endpoints']):
        assert k not in r1 and k not in r2 and k not in r3
        mode=['ellipse plane excludes endpoint cell']*2
        extra=None
    else:
        b=r1[k]
        assert (b['frame'],b['i'],b['ellipse'])==(a['frame'],a['config'],a['ellipse'])
        assert set(z['fin'] for z in a['endpoints'])==set(z['fin'] for z in b['vertices'])
        excluded=[any(exclude(q[model]['rangeSigns']) for q in b['vertices']) for model in ('raw','geometric')]
        if excluded[1]:
            assert excluded[0] and k not in r2 and k not in r3
            mode=['ellipse equation excludes endpoint cell']*2
            extra=None
        else:
            c,d=r2[k],r3[k]
            assert (c['digest'],c['config'],c['stream'],c['ellipse'])==(a['frame'],a['config'],a['stream'],a['ellipse'])
            assert (d['frame'],d['cfg'],d['stream'],d['ellipse'])==(a['frame'],a['config'],a['stream'],a['ellipse'])
            assert {(x['fin'],x['face'],x['support'],x['kind']) for x in c['supports']}=={
                    (x['fin'],x['face'],x['support'],x['kind']) for x in d['peers']}
            assert all(p['geometric']==p['raw']=='noCommonOpenArc' for p in d['peers'] if p['kind']=='CYLINDER')
            unit=any(p.get('literalUnitCylinderAxis') for p in d['peers'])
            disjoint=any(p['state']=='parallel disjoint' for p in c['supports'])
            geom='literal unit-axis cylinder has no common arc' if unit else 'stated geometric nonunit cylinder has no common arc'
            mode=['ellipse equation excludes endpoint cell' if excluded[0] else geom,geom]
            extra='additional disjoint peer plane' if disjoint else None
    assert all(mode)
    for j,v in enumerate(mode):counts[j][v]+=1
    cases.append(dict(h=k[0],edge=k[1],cfg=a['config'],frame=a['frame'],ellipse=a['ellipse'],
                      raw=mode[0],geometric=mode[1],extra=extra))
assert len(cases)==66 and sum(x['extra'] is not None for x in cases)==7
print(json.dumps(dict(counts=dict(raw=counts[0],geometric=counts[1]),cases=cases,
                      inputs=[sha256(p.read_bytes()).hexdigest() for p in paths]),
                 sort_keys=True,separators=(',',':')))
