import json,sys
from pathlib import Path
O=json.loads(Path(sys.argv[1]).read_bytes())
assert O['counts']==dict(clockComparable=42,clockCopy=0,guarded=42,older=8,scope=42,swappedClockCopy=0)
D=[]
for h,i,c,cfg,a,z,x,v,digest,p,end,t,shift,near,own,swap,_ in O['rows']:
    assert len(h)==len(digest)==64 and 0<=p<end<a<x<x+4<=z and 0<v<=c
    assert not any(any(qq) for qq in shift) and near and not own and not swap
    D.append([h,i,x,x+4,'featureTailLegacyBlock.savedReleaseLE32','outside',a,z,
              'feature.tail','parameterLeadIn.prefixWordsUnknown',digest])
assert len({tuple(r[:4]) for r in D})==len(D)==42
print(json.dumps(D,separators=(',',':')))
