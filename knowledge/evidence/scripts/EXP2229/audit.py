from collections import Counter
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1])
def read(e,name):
    p=s/f'EXP{e}'/name
    f=p.read_bytes()
    return json.loads(lzma.decompress(f) if name.endswith('.xz') else f)

scope=read(2224,'proof.json')['code18000']
assert len(scope)==16 and all(x['primaryFaces'] and x['selection']!='unresolved' for x in scope)
p={x['h']:x for x in read(1945,'merged.json.xz')['perSource'] if x['code']==18000}
q={x['h']:x for x in read(2166,'proof.json.xz')['sources'] if x['code']==18000}
r={x['h']:x for x in read(2156,'proof.json.xz')['sources'] if x['code']==18000}
cells={x['h']:x for x in read(2225,'proof.json')['sources']}
assert p.keys()=={x['h'] for x in scope}
C=Counter();proof=[]
for x in sorted(scope,key=lambda x:x['h']):
    h,c=x['h'],x['config']
    a=p[h];assert a['config']==c
    count=a['distinct']
    excludes=count.get('literal mismatch excludes',0)
    overlaps=count.get('literal mismatch overlaps',0)
    m=dict(h=h,code=18000,config=c,primaryFaces=x['primaryFaces'])
    if excludes+overlaps:
        C['directPlaneIncidenceRefusal']+=1
        C['sourcesWithAtLeastOneIndependentCellExclusion']+=bool(excludes)
        m.update(witness='directPlaneIncidenceRefusal',evidence='EXP1945',pointPlanePairs=excludes+overlaps,
                 independentCellExclusions=excludes)
    elif h.startswith('3e41786b'):
        u=r[h];assert u['config']==c
        bad=[v['edge'] for v in u['results'] if any(f['type']=='CYLINDER' and f['status']=='strictWholeLocusMismatch'
                for f in v.get('uses',[]))]
        assert len(bad)==4
        C['vertexlessCircleAndCylinderRefusal']+=1
        m.update(witness='vertexlessCircleAndCylinderRefusal',evidence='EXP2156',
                 exactFrame=u['frame'],edgeIDs=bad)
    else:
        u=q[h];z=cells[h]
        assert u['config']==z['config']==c and u['frame']==z['frame'] and u['body']==z['body']
        closed=[j['cylinder'] for j in z['groups'] if j['commonRadiusWithinSavedCell']=='closedCellsExclude']
        miss=[i['edge'] for i in u['results'] if i['arc'] is None and
              any(a and not b for a,b in i['points'])]
        assert closed and miss
        C['directCircleEndpointRefusal']+=1
        m.update(witness='directCircleEndpointRefusal',evidence=['EXP2166','EXP2225'],
                 exactFrame=u['frame'],edgeIDs=miss,closedRadiusCellExclusions=closed)
    proof.append(m)
assert C['directPlaneIncidenceRefusal']==13 and C['vertexlessCircleAndCylinderRefusal']==1 and C['directCircleEndpointRefusal']==2
print(json.dumps(dict(counts=C,saveCode=18000,checkedSelectedSources=16,proof=proof),sort_keys=True,separators=(',',':')))
