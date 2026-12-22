import json,sys
from pathlib import Path
rank=Path(sys.argv[1]);source=Path(sys.argv[2])
R={(h,i,a,z):[l,r] for h,i,c,a,z,l,r,n,k in json.loads(rank.read_bytes())['rows'] if k=='Config-N-ResolvedFeatures'}
rows=[]
for q in json.loads(source.read_bytes()):
    h,i,a,z=(q[k] for k in ('h','i','a','z'))
    left,right=R[h,i,a,z]
    assert (left,right)==('copiedNamingLink.savedSecond','copiedNamingLink.shortTag') and z-a==32
    m=q['own']
    if not (q['guard'] and m['middlePrimary'] and m['middleDistinctSameBody'] and m['middleMixEligible'] and not any(m['middleShift']+m['middleMix'])):
        continue
    assert len(h)==64 and len(q['digest'])==64 and q['c']==18000
    assert m['middleNames']==m['middleDistinctSameBody'] and set(m['middleTypes'])=={'124'}
    for offset,field in ((20,'featureIdLE32'),(24,'savedSecondLE32')):
        rows.append([h,i,a+offset,a+offset+4,'copiedNamingLink.middleNativeStamp.'+field,'outside',a,z,left,right,q['digest']])
assert len(rows)==288
assert len({(h,i,x) for h,i,a,z,*_ in rows for x in range(a,z)})==1152
print(json.dumps(rows,separators=(',',':')))
