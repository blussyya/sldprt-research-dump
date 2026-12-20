"""Compare duplicated release lead-in tuples with literal box records."""
import base64
import hashlib
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys
from collections import defaultdict,Counter

EXTRACT=Path(sys.argv[2])
s=EXTRACT.read_text()
exec(s[:s.index('matched=[]')])
BOX=b'\xff\xff\x01\x00\x12\x00moBBoxCenterData_c'
SENT=struct.pack('<2d',1e100,1e100)
RELEASE=bytes.fromhex('ffff000003ffffffff00000000000080bf')
HEAD=re.compile(rb'\x01\x00[\x00-\xff][\x80-\xfe]\x01\x00\x00\x00')

def tuple_ok(b,q):
    v=struct.unpack_from('<4d',b,q)
    return all(math.isfinite(x) and abs(x)<10 for x in v) and v[3]>1e-8 and max(abs(x) for x in v[:3])>1e-12

def literal(b):
    for m in re.finditer(re.escape(BOX),b):
        a=m.end()
        if a+50>len(b)or b[a:a+4]!=bytes.fromhex('01000000')or not tuple_ok(b,a+4):continue
        n=struct.unpack_from('<H',b,a+44)[0]
        z=a+46+4*n
        if n>1024 or z+6>len(b):continue
        tag=struct.unpack_from('<H',b,z+4)[0]
        if tag in (0x7fff,0xffff):continue
        yield (a+4,m.start(),n,z)

def frames(b,a,z):
    if not (b.find(RELEASE,max(a,z-40),z)>=0):return []
    H=list(HEAD.finditer(b,a,z))
    out=[]
    for i,m in enumerate(H):
        x=m.end()
        if x+32>z or not tuple_ok(b,x):continue
        for n in H[i+1:]:
            y=n.end()
            if y+32>z or y-x<80 or m[0]!=n[0]:continue
            if b[x:x+32]!=b[y:y+32]:continue
            if b.count(SENT,x+32,n.start())!=2:continue
            out.append([x,y])
    return out

rows=[];counts=Counter()
def audit(h,i,c,b,wins):
    sources=list(literal(b)); sha=hashlib.sha256(b).hexdigest()
    for a,z in wins:
        counts['ranges']+=1
        for x,y in frames(b,a,z):
            counts['framedPairs']+=1
            own=[(l,t,n,z0) for l,t,n,z0 in sources if b[x:x+32]==b[l:l+32]]
            if own:
                counts['literalMatches']+=1
                counts['shiftedSource']+=sum(b[x:x+32]==b[l+d:l+d+32]for l,*_ in own for d in (-4,-2,2,4))
                counts['shiftedTarget']+=sum(b[p+d:p+d+32]==b[l:l+32]for l,*_ in own for p in [x,y]for d in (-4,-2,2,4))
            rows.append([h,i,c,a,z,x,y,own,sha])

if sys.argv[1]=='net':
    for line in sys.stdin:
        h,i,c,v=json.loads(line); b=base64.b64decode(v);counts['streamsWithMarker']+=1
        wins=[]
        for m in re.finditer(re.escape(RELEASE),b):
            a=max(0,m.start()-445)
            if b.count(SENT,a,m.start())<2:continue
            wins.append((a,m.end()+min(12,len(b)-m.end())))
        audit(h,i,c,b,wins)
else:
    S,ROOT,CENSUS=map(Path,sys.argv[3:])
    atlas=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    group=next(r for r in json.loads(CENSUS.read_text()) if
               (r['left'],r['right'])==('copiedNamingLink.savedSecond','parameterRelease.savedRelease'))
    scope=defaultdict(lambda:defaultdict(list))
    for h,i,c,a,z in group['rows']:scope[h][i].append((a,z))
    for p in sorted(ROOT.rglob('*')):
        if p.suffix.lower()!='.sldprt' or 'not-a-part'in p.parts or '.git'in p.parts:continue
        raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest();rr=scope.pop(h,None)
        if not rr:continue
        c,_,_,spans,tab=atlas[h]
        for i,wins in rr.items():
            assert tab[i][0]=='Config-N-ResolvedFeatures'
            audit(h,i,c,extract(raw,spans,i,tab[i][1]),wins)
    assert not scope
print(json.dumps(dict(counts=counts,rows=sorted(rows)),separators=(',',':')))
