"""Compare guarded code-9000 RF nodes with independently checked state cells."""
import base64
from collections import Counter
import json
import lzma
from pathlib import Path
import struct
import sys

p=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(p/'EXP203'),str(p/'EXP170')]
from feature_nodes import body,candidates,features_tag

# Use the fixture hash already validated by the published workbook proof.
proof,= [r for r in json.load(lzma.open(p/'EXP1022'/'checked.json.xz'))['rows']
         if r['file'].startswith('118a3cb0')]
H=proof['file']
scope,= [r for r in json.loads(Path(sys.argv[2]).read_text())['rows'] if r['h']==H]
assert scope['status']=='agrees' and scope['xml']==268
xmlids=set(scope['xmlIds'])&set(scope['typedModels'])&set(scope['ids'])
source={(x['config'],x['feature']):x['flag'] for x in proof['states']
        if x['tableFlag']==x['flag'] and x['config'] in xmlids}
old={(r['stream'],x['id']) for r in json.load(lzma.open(p/'EXP1015'/'checked-native-own.json.xz'))
     if r['file']==H for x in r['rows']}
u32=struct.Struct('<I').unpack_from
rows=[]; seen=set()
for ln in sys.stdin:
    h,c,cfg,i,packed=json.loads(ln)
    if h!=H or cfg not in xmlids: continue
    assert c==9000
    b=base64.b64decode(packed)
    xs=list(candidates(b,features_tag(b)))
    for j,(a,z,k,name) in enumerate(xs):
        if (cfg,k) not in source:continue
        limit=xs[j+1][0] if j+1<len(xs) else len(b)
        assert (cfg,k) not in seen and b[a+2:a+5]==b'\xff\xfe\xff' and z+24<limit
        assert u32(b,z-4)[0]==k
        seen.add((cfg,k)); v=source[cfg,k]
        try:
            parsed=body(b,z,limit,c)[0]
        except (AssertionError,ValueError,IndexError,struct.error):
            parsed=None
        rows.append(dict(cfg=cfg,stream=i,id=k,start=a,afterId=z,at=z+18,
                         typedPrefixBefore=a>=2 and int.from_bytes(b[a-2:a],'little')>=32768,
                         workbook=v,read=u32(b,z+18)[0],old=(i,k) in old,
                         shifts=[u32(b,z+18+d)[0] for d in (-4,-2,-1,1,2,4)],
                         countPrefixRead=bool(parsed),
                         laterPrefixWord=u32(b,parsed[1]+4)[0] if parsed else None))
assert seen==set(source)
print(json.dumps(dict(h=H,scope=sorted(xmlids),rows=sorted(rows,key=lambda x:(x['cfg'],x['id']))),
                 separators=(',',':'),sort_keys=True))
