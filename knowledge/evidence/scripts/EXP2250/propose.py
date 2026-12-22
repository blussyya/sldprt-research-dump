import json,sys
from pathlib import Path
rank,proof=map(Path,sys.argv[1:])
R={(h,i,a,z):[l,r] for h,i,c,a,z,l,r,n,k in json.loads(rank.read_bytes())['rows'] if k=='Config-N-ResolvedFeatures'}
rows=[]
for h,i,c,a,z,p,n,m,digest,match,shift,frame,counts,latest in json.loads(proof.read_bytes())['rows']:
    left,right=R[h,i,a,z]
    assert (left,right)==('shortFeatureBoxTransition.localTagsAndWordsUnknown','shortFeatureBox.saveCodeCopy')
    assert len(h)==len(digest)==64 and p==a-6+48+2*n and z==p+12+48+2*m
    assert a<p<p+2<z
    if match and latest and not shift and not frame and not counts:
        rows.append([h,i,p,p+2,'shortFeatureBoxTransition.interListSavedReleaseLE16','outside',a,z,left,right,digest])
assert len(rows)==179
assert len({(h,i,x) for h,i,p,q,*_ in rows for x in range(p,q)})==358
print(json.dumps(rows,separators=(',',':')))
