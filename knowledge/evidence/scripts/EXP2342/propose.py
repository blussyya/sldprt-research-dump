import json,sys
from pathlib import Path
scope,O=[json.loads(Path(x).read_bytes()) for x in sys.argv[1:3]]
S={(h,i,c,cfg,a,z,p):(dg,a,z) for h,i,c,cfg,a,z,dg,p in scope['rows']}
out=[]
for r in O:
    h,i,c,cfg,a,z,p,dg=[r[k] for k in ('h','i','code','cfg','a','z','p','digest')]
    assert S.pop((h,i,c,cfg,a,z,p))==(dg,a,z)
    C=r['own']
    if not C['namedAtom'] or r['adjacent']!='zero' or any(C['shift']) or C['indexOnly']:continue
    assert all(x[-1]==1 for x in C['hits']) and z-p==303
    for q,k in ((p+11,'pairedBackup.nativeBodyAtomLE32'),(p+123,'pairedBackup.repeatedNativeBodyAtomLE32')):
        assert a<=q<q+4<=z and len(h)==len(dg)==64
        out.append([h,i,q,q+4,k,'outside',a,z,'copiedNamingLink.savedSecond','parameterRelease.savedRelease',dg])
assert not S and len(out)==12 and sum(z-a for h,i,a,z,*_ in out)==48
print(json.dumps(out,separators=(',',':')))
