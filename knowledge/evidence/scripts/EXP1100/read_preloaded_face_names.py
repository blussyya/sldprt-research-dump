"""Bind preloaded cap and side class tags to checked local stamped references."""
import json
import lzma
from pathlib import Path
import struct
import sys

root,maps=map(Path,sys.argv[1:3])
scripts=Path(__file__).resolve().parents[1]
scripts=scripts.resolve()
sys.path.insert(0,str(scripts/'EXP183'))
from arrays import inputs

classes=json.load(open(scripts/'EXP830'/'checked-cap-cycle-preloads.json'))['rows'][0]
kind={j|0x8000:name for j,name in classes[8] if name!='moFR_c'}
checked=json.loads(lzma.decompress((scripts/'EXP781'/'verified-preloaded-contexts.json.xz').read_bytes()))
only,=[r for r in checked['rows'] if r[0]==classes[0]]
out=[]
for f in inputs(root,maps):
    if not f['sha'].startswith(classes[0]):
        continue
    s=next(s for s in f['streams'] if s['id']==only[2])
    b=s['data']
    for pos in only[13]:
        a=pos-4
        if a<0 or a+28>len(b):
            continue
        tag,ctx,fr,doc,owner,stamp,*words=struct.unpack_from('<4H2I3i',b,a)
        assert fr==0x8042 and doc==only[6]
        if tag not in kind or ctx:
            continue
        if words[1:]!=([-1,0] if tag==0x8040 else [0,0]):
            continue
        out.append(dict(file=f['sha'],stream=s['id'],code=f['version'],at=a,end=a+28,family=kind[tag],
                        owner=owner,stamp=stamp,keys=words))
print(json.dumps(out,sort_keys=True,indent=1))
