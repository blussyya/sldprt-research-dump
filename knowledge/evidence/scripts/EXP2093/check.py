"""Move only two already parsed header fields into independently checked outside gaps."""
from pathlib import Path
from collections import Counter,defaultdict
import base64
import json
import lzma
import struct
import sys

S,W=map(Path,sys.argv[1:])
sys.path.insert(0,str(S/'EXP210'))
from header_logs import declare,read

known=json.load(lzma.open(S/'EXP2086/original.json.xz','rt'))
scope=defaultdict(list)
for h,i,c,a,z,l,r,n,k in json.loads(W.read_text()):
    assert l=='configHeader.idWordUnknown' and k=='Config-N'
    scope[h,i].append([a,z])
want={h:(c,i,e,rr) for h,c,i,hh,e,l,o,v,rr,*_ in known['rows'] if rr}
seen=set()
hits=[]
unknown=[]
counts=Counter()
for line in sys.stdin:
    h,c,ns,rs=json.loads(line)
    if h not in want:continue
    code,hi,end,rows=want[h]
    assert c==code and h not in seen
    seen.add(h)
    items={i:(name,digest,base64.b64decode(raw)) for i,name,digest,raw in rs}
    head=items[hi][2]
    stop,_,_,spans=read(head,code)
    assert stop==end
    for _,i,shift,sha,*_ in rows:
        assert items[i][1]==sha
        block=items[i][2]
        for a,z,typ in spans:
            u,v=a+shift,z+shift
            if not any(p<=u<v<=q for p,q in scope[h,i]):continue
            assert head[a:z]==block[u:v]
            if typ=='beforeExternalObjectUnknown':
                unknown.append([h,i,u,v]);continue
            assert typ in ('classDeclaration','externalObjectCount')
            label='embeddedConfigHeader.externalObjectListClass' if typ=='classDeclaration' else 'embeddedConfigHeader.externalObjectCount'
            if typ=='classDeclaration':
                assert head[a:z]==declare('moExtObjectList_c')
            else:
                assert z-a==2 and 0<struct.unpack_from('<H',head,a)[0]<4
            hits.append([h,i,u,v,label]);counts[label]+=v-u
assert sorted(counts.values())==[24,276]
assert seen==want.keys() and len(hits)==24 and sum(z-a for h,i,a,z in unknown)==216
print(json.dumps({'rows':sorted(hits),'unchangedUnknown':sorted(unknown),'counts':counts},
                 sort_keys=True,separators=(',',':')))
