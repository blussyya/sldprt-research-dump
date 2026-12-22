from pathlib import Path
import json,sys
rank,proof=map(Path,sys.argv[1:])
R={(h,i,a,z):[l,r] for h,i,c,a,z,l,r,n,k in json.loads(rank.read_bytes())['rows'] if k=='Config-N-ResolvedFeatures'}
rows=[]
for h,i,c,a,z,p,q,k,named,scoped,exact,shift,wrong,digest,clock_sources in json.loads(proof.read_bytes())['rows']:
    l,r=R[h,i,a,z]
    assert (l,r)==('copiedNamingLink.savedSecond','feature.name')
    if not(named and len(scoped)==1 and exact and not shift and len(clock_sources)==1):continue
    assert scoped[0]==clock_sources[0][0] and clock_sources[0][1]<a and a<p<q<q+8<z
    for off,role in [(0,'planeFeatureIdLE32'),(4,'planeSavedSecondLE32')]:
        rows.append([h,i,q+off,q+off+4,'parallelPlaneReference.'+role,'outside',a,z,l,r,digest])
assert len(rows)==2
print(json.dumps(rows,separators=(',',':')))
