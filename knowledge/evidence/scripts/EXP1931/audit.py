"""Separate exact saved geometry from changed schema, IDs and attributes."""
from collections import Counter
from hashlib import sha256
import json,sys

lo,hi=json.load(sys.stdin)
assert (lo['code'],hi['code'])==(4700,15000)
assert lo['initial'][1:]==hi['initial'][1:]
assert lo['stages']==hi['stages'] and lo['history']==hi['history']
assert len(lo['history'])==2 and all(not q[1].get('BODY') and not q[1].get('FACE') for q in lo['history'])
assert [q[0] for q in lo['history']]==[115,116]
assert lo['attr']==hi['attr']
meta={k: (set(fields),owner,typ,name) for k,fields,owner,typ,name in lo['attr']}
A={t[0]:t[1:] for t in lo['fields']}
B={t[0]:t[1:] for t in hi['fields']}
assert len(A)==len(B)==113 and A.keys()==B.keys()==set(range(1,114))
hist=Counter()
byte=Counter()
counts=Counter()
arrays=[]
adds=[]
ids=Counter()
ownerKinds=Counter()
faceFlags={}
lastFeature=None
for i in sorted(A):
    x,y=A[i],B[i]
    assert x[:2]==y[:2]
    hist[x[0]]+=1
    a,b=({w[0]:w[1:] for w in z[-1]} for z in (x,y))
    assert len(a)==len(x[-1]) and len(b)==len(y[-1]) and not a.keys()-b.keys()
    for k in sorted(a.keys()|b.keys()):
        r,t=a.get(k),b[k]
        if r is None:
            byte['new fields']+=t[1]
            counts['new fields']+=1
            assert (t[0]=='d' and k=='BODY.lowest_node_id') or (t[0]=='p' and t[3]==0)
            adds.append([i,k,t[0],t[1],t[3]==0 if t[0]=='p' else None])
            continue
        assert r[:2]==t[:2]
        if r[2]==t[2]:
            byte['identical fields']+=r[1]
            counts['identical fields']+=1
            continue
        byte['changed fields per frame']+=r[1]
        counts['changed fields']+=1
        assert r[0] in ('d','f') and t[0]==r[0]
        if k not in ('INT_VALUES.values','REAL_VALUES.values'):
            assert k.endswith('.node_id') or k in ('WORLD.highest_id','WORLD.current_id','BODY.highest_node_id')
            counts['changed ID fields']+=1
            if k.endswith('.node_id'):
                assert isinstance(r[3],int) and isinstance(t[3],int)
                ids[t[3]-r[3]]+=1
            continue
        attr=[(owner,typ,name) for fs,owner,typ,name in meta.values() if i in fs]
        assert len(attr)==1 and len(r[3])==len(t[3])
        owner,typ,name=attr[0]
        changed=[j for j,(x,y) in enumerate(zip(r[3],t[3])) if x!=y]
        assert changed
        arrays.append([i,k,owner,typ,name if len(name)!=64 else None,len(r[3]),changed])
        ownerKinds[typ]+=1
        if name=='FACE_ID_2001':
            faceFlags.setdefault(owner,[]).append((tuple(changed),r[3],t[3]))
        if name=='LAST_BODY_MODIFYING_FEATURE_ID':
            assert changed==[0] and len(r[3])==1 and typ=='BODY'
            lastFeature=(r[3][0],t[3][0])
assert len(faceFlags)==4 and all(len(v)==2 for v in faceFlags.values())
assert lastFeature is not None and lastFeature[0]!=lastFeature[1]
for f,pair in sorted(faceFlags.items()):
    by={p[0]:p[1:] for p in pair}
    assert set(by)=={(0,),(1,2)}
    old,new=by[(1,2)]
    assert (old[1],new[1])==lastFeature and old[2]!=new[2]
    assert old[0]==new[0] and len(old) in (5,6)
    assert len(by[(0,)][0])==2 and (by[(0,)][0][0]!=by[(0,)][1][0])
assert len(arrays)==15 and ownerKinds=={'FACE':12,'BODY':3}
assert sum(ids.values())==54 and counts['changed ID fields']==57
left,right=(Counter({k:sum(z[2] for z in v['outer'] if z[0]==k) for k in {s[0] for s in v['outer']}}) for v in (lo,hi))
assert set(left)==set(right)
assert {t for t in left if left[t]!=right[t]}=={'schema_edit'}
assert right['schema_edit']-left['schema_edit']==223
for q,o,n in ((lo,left,0),(hi,right,byte['new fields'])):
    assert sum(o.values())+byte['identical fields']+byte['changed fields per frame']+n==q['length']
data=dict(sourceCodes=[lo['code'],hi['code']], expandedBytes=[lo['length'],hi['length']],
    matchedIndexAndClassNodes=sum(hist.values()),editedSchemaWidths=[left['schema_edit'],right['schema_edit']],
    payloadFieldCounts=counts,payloadBytes=byte,addedFields=adds,changedAttributeArrays=arrays,
    changedObjectIDDifferenceCounts=ids,priorStageIDs=[i[0] for i in lo['history']],
    priorStagesHaveBODY=False,stageOperationRostersEqual=True,firstBoundaryFieldHashesEqual=True,
    earlierTypedRosterCountsEqual=True,faceNamingChangesFollowSameConfigBodyFeature=True,
    sourceFiles=[lo['h'],hi['h']])
print(json.dumps(data,separators=(',',':'),sort_keys=True))
