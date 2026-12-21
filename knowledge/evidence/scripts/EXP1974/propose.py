"""Require exact typed Original slots and independently confirmed support selection."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

proof,scripts,audit=map(Path,sys.argv[1:])
data=lzma.decompress((scripts/'EXP1969/residual.ndjson.xz').read_bytes())
digest=sha256(data).hexdigest()
assert digest=='00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c'
K={'SP_CURVE.attributes_groups':'localSPCurve.attributesGroupsLiteralNull',
   'INTERSECTION.attributes_groups':'localIntersection.attributesGroupsLiteralNull',
   'INTERSECTION.geometric_owner':'localIntersection.geometricOwnerLiteralNull',
   'BLENDED_EDGE.blend_type':'localBlend.rollingBallTypeCode',
   'BLENDED_EDGE.range':None,
   'BLENDED_EDGE.thumb_weight':'localBlend.unitThumbWeightPairBE64',
   'BLENDED_EDGE.boundary':'localBlend.boundaryLiteralNull',
   'BLENDED_EDGE.start':'localBlend.startLiteralNull',
   'BLENDED_EDGE.end':'localBlend.endLiteralNull',
   'BLEND_BOUND.boundary':'localBlendBound.reversedSupportSelectorBE16'}
F={}
for h,i,j,r in map(json.loads,data.splitlines()):
    assert len(h)==64 and (h,i,j) not in F
    assert all(x[1]<=y[0] for x,y in zip(r,r[1:]))
    F[h,i,j]={(a,z,k):v for a,z,k,v in r if k in K}
assert len(F)==289 and sum(z-a for r in F.values() for a,z,k in r)==150
out=[];count=Counter();roles=Counter();peer=Counter();seen=set()
for q in sorted(json.loads(proof.read_bytes()),key=lambda v:(v['h'],v['stream'],v['frame'])):
    h,i,j=q['h'],q['stream'],q['frame']; assert (h,i,j) not in seen
    seen.add((h,i,j))
    pending=F[h,i,j].copy()
    spans=[]
    for a,z,k,node,v,owner,body,attrs,geo,ring,good in q['curves'].get('checked',[]):
        assert pending.pop((a,z,k))=='p' and z-a==2 and v==0 and good and not attrs and body>0
        if k.startswith('SP_CURVE.'):assert owner in ('BODY-list','BODY-root') and geo==ring==1
        else:assert owner=='EDGE' and geo==ring==0
        spans.append([a,z,K[k],1974,'plain']);count[k]+=z-a;roles[k+':'+owner]+=1
    for a,z,k,node,role,g,info,types,checks in q['blends'].get('extras',[]):
        decl=pending.pop((a,z,k))
        assert g and g['own']==5 and g['spine']>0 and [s[1] for s in g['supports']]==['CONE','CYLINDER']
        assert all(not b for a0,b in checks)
        count['blend raw shifted']+=sum(a0 for a0,b in checks)
        if k=='BLENDED_EDGE.range':
            assert decl=='f' and not role and z-a==16
            count['range withheld']+=z-a;continue
        assert role==K[k]
        if k=='BLEND_BOUND.boundary':
            tag,chosen,peers,reason=info
            assert decl=='n' and z-a==2 and chosen==g['supports'][1-tag] and peers==[chosen[0]] and not reason
            assert peers!=[g['supports'][tag][0]]
            peer[str(tag)+':'+chosen[1]]+=1
        elif k=='BLENDED_EDGE.blend_type':assert decl=='c' and z-a==1 and info=='R'
        elif k=='BLENDED_EDGE.thumb_weight':assert decl=='f' and z-a==16 and info is True
        else:assert decl=='p' and z-a==2*info and types==['literalNull']*info
        spans.append([a,z,role,1974,'plain']);count[k]+=z-a
    assert not pending
    if not spans:continue
    spans.sort()
    assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
    out.append([h[:8],i,j,spans])
assert seen==set(F)
assert count['range withheld']==32 and sum(z-a for _,_,_,r in out for a,z,*_ in r)==118
assert peer=={'0:CYLINDER':2,'1:CONE':2}
delta=json.dumps(out,separators=(',',':'))+'\n'
stats=dict(priorSHA256=digest,deltaSHA256=sha256(delta.encode()).hexdigest(),counts=count,placements=roles,selector=peer,
           frames=len(out),parts=len({h for h,i,j,r in out}))
audit.write_text(json.dumps(stats,sort_keys=True,separators=(',',':'))+'\n')
print(delta,end='')
