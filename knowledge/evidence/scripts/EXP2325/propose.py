import json,sys
from pathlib import Path
O=json.loads(Path(sys.argv[1]).read_bytes())
assert O['counts']['positive']==2
out=[]
for h,i,c,cfg,a,z,x,dg,n,exact,typed,sh,rs,ls,following,wrong,positive,overlap,rev,siblings in O['rows']:
    if not positive or overlap:continue
    assert c==13000 and cfg==0 and z-a==86 and x==a+24 and x+32<=z
    assert len(h)==len(dg)==64 and len(exact)==1 and exact==typed
    assert exact[0][2]<a and not (any(sh) or rs or ls or rev)
    for p,q,k in ((x,x+24,'topologyBox.literalCentreCopyXYZLE64'),(x+24,x+32,'topologyBox.literalDiagonalCopyLE64')):
        out.append([h,i,p,q,k,'outside',a,z,'copiedNamingLink.savedSecond','topologyReference.shortTag',dg])
assert sum(q-p for h,i,p,q,*_ in out)==64 and len(out)==4
print(json.dumps(out,separators=(',',':')))
