from pathlib import Path
from collections import Counter
import json,lzma,sys
S=Path(sys.argv[1]); a=json.load(open(sys.argv[2]))['rows']
u=[r for r in a if r['member'] is None]
assert len(u)==16 and len({r['h']for r in u})==8
C=Counter()
for r in a:
 k=tuple(r['nativeFlags'][x][1] for x in ('state','nom_geom_state','body_type'))
 C[(r['outerFlag'],str(r['member']),*k)]+=1
 assert not r['shifted']
assert C=={(0,'None',1,1,1):16,(1,'0',1,1,1):8,(0,'1',1,1,1):145,(0,'1',1,1,3):120}
def imported(r):
    return r['classLiteral'] and r['classLiteral'][0][1]=='moMBimport_c' and r['keywordRoles']==['Multi_CAD_Imported'] and r['config']==r['rfCfg']==0
assert all(imported(r) and r['modifierMatchesOwner'] and r['activeFeaturesModel'] for r in u)
peers=[r for r in a if imported(r) and r['member'] is not None]
assert len(peers)==2 and all(r['member']==1 and r['modifierMatchesOwner'] and r['activeFeaturesModel']for r in peers)
assert {r['code']for r in peers}=={14000,17000}
seen={r['h'] for r in u+peers}
old=json.load(lzma.open(S/'EXP1020/checked-own.json.xz'))
frames={r['h']:r for r in u+peers}
side=[]
for row in old['rows']+old['empty']:
    h=row['file']
    if h not in seen:continue
    seen.remove(h)
    R=frames[h]
    own=[x for x in row.get('owners',[])if x['feature']==R['feature'][3]]
    pairs=[x for x in row.get('pairs',[])if x['feature']==R['feature'][3] and x['config']==R['config']]
    assert not pairs
    if own:
        assert len(own)==1 and own[0]['flag']==0 and not row.get('refs')
        v=[own[0]['at'],own[0]['flagAt'],own[0]['feature'],own[0]['flag']]
    else:v=[]
    side.append([h,row['stream'],row.get('shape'),v])
assert not seen and len(side)==10 and sum(bool(r[3])for r in side)==2
print(json.dumps(dict(
    rawStateCounts=[[*k,v]for k,v in sorted(C.items())],
    unmarkedFiles=8,unmarkedFrames=16,explicitSameClassControls=[[r['h'],r['code'],r['frame']]for r in peers],
    cnfgObjsControls=sorted(side),independentSavedMemberAssigned=False),
    sort_keys=True,separators=(',',':')))
