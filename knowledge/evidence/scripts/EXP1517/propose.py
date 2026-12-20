"""Bind confirmed manager offsets to the physical atlas stream."""
from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma
from pathlib import Path
import sys,zlib
S,ROOT,RESULT,SCOPES=map(Path,sys.argv[1:])
A=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
data=json.load(RESULT.open())['rows']
scope={}
for _,l,r,rr in json.load(SCOPES.open()):
    if (l,r)==('managerObjects.configurationString','managerCreationList.creationListClass'):
        for h,i,c,a,z in rr:scope.setdefault((h,i),[]).append((a,z))
W=defaultdict(list)
for row in data:W[row[0]].append(row)
out=defaultdict(list);counts=Counter()
for f in ROOT.rglob('*'):
    if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
    b=f.read_bytes();h=sha256(b).hexdigest()
    for _,i,c,at,cfg,ranges,own,shift,left,digest in W.pop(h,[]):
        c0,_,_,extents,ss=A[h]
        assert c==c0 and ss[i][0]=='CMgr'
        chunks=[]
        for a,z,k,*r in extents:
            if r and r[0]==i and k in ('stream','miniStream','deflate'):
                chunks.append((0 if k=='deflate' else r[1],zlib.decompress(b[a:z],-15) if k=='deflate' else b[a:z]))
        extracted=b''.join(z for _,z in sorted(chunks))
        assert len(extracted)==ss[i][1] and sha256(extracted).hexdigest()==digest
        assert not shift and own and all(x[1]==cfg for x in own)
        assert all(any(x<=a<z<=y for x,y in scope[h,i]) for a,z in ranges)
        for (a,z),k in zip(ranges,('externalPathCString','documentNameCString','referencedConfigurationCString')):
            label='cmgrExternalCopy.'+k
            out[h[:8],i].append([a,z,label]); counts[label]+=z-a
assert not W
result=[]
for (h,i),rs in sorted(out.items()):
    rs.sort()
    assert all(z<=p for (a,z,l),(p,q,m) in zip(rs,rs[1:]))
    result.append([h,i,None,rs])
assert sum(counts.values())==2592 and sum(len(x[3]) for x in result)==39
print(json.dumps(dict(ranges=result,bytes=counts),sort_keys=True,separators=(',',':')))

