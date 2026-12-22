import json,sys
from pathlib import Path
R={(h,i,a,z):(l,r) for h,i,c,a,z,l,r,n,k in json.loads(Path(sys.argv[1]).read_bytes())['rows']
   if k=='Config-N-ResolvedFeatures'}
P=[]
for r in json.loads(Path(sys.argv[2]).read_bytes())['rows']:
    h,i,a,z,p=(r[k] for k in ('h','i','a','z','offset'))
    l,q=R[h,i,a,z]
    assert (l,q)==('parameterDisplayTail.emptyCString','feature.name')
    assert r['literal']<r['source']<r['sourceRelease']<r['sourceStop']<=a<r['target']<p<p+4<r['targetStop']<z
    assert r['sourceStop']-r['source']==r['targetStop']-r['target']==121
    assert p-r['target']==r['sourceRelease']-r['source']==81
    assert r['c']==17000 and r['agreesFinalHistory'] and r['agreesSavedDirectory'] and not r['shifted']
    P.append([h,i,p,p+4,'parameterDisplayTail.componentSavedReleaseLE32','outside',a,z,l,q,r['digest']])
assert len(P)==1
print(json.dumps(P,separators=(',',':')))
