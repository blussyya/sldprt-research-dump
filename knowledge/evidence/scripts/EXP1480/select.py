"""Locate long transition candidates in the closed RF atlas gap inventory."""
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys
from collections import Counter,defaultdict

S,ROOT,CENSUS,EXTRACT=map(Path,sys.argv[1:])
source=EXTRACT.read_text()
exec(source[:source.index('matched=[]')])
atlas=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
r=next(x for x in json.loads(CENSUS.read_text()) if (x['left'],x['right'])==
       ('copiedNamingLink.savedSecond','topologyReference.shortTag'))
D=defaultdict(lambda:defaultdict(list))
for h,i,c,a,z in r['rows']:D[h][i].append((a,z))
rows=[];hist=Counter()
for p in sorted(ROOT.rglob('*')):
    if p.suffix.lower()!='.sldprt' or 'not-a-part'in p.parts or '.git'in p.parts:continue
    raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest();rs=D.pop(h,None)
    if not rs:continue
    for i,rr in rs.items():
        b=extract(raw,atlas[h][3],i,atlas[h][4][i][1])
        d=hashlib.sha256(b).hexdigest()
        for a,z in rr:
            if z-a not in (94,100):continue
            hist['width']+=1
            t,c,l,v,n=struct.unpack_from('<HIIII',b,z)
            if not (0x8000<=t<0xffff and (c,l) in [(1,0),(0xffffffff,0xffffffff)] and 1<=v<=4096 and
                    b[z+22:z+38]==struct.pack('<2d',1e100,1e100)):continue
            hist['right']+=1
            one,tag,count=struct.unpack_from('<HHI',b,a+24)
            if one!=1 or count!=1 or not 0x8000<=tag<0xffff:continue
            hist['shape']+=1
            nt,_,_,_,owner,stamp=struct.unpack_from('<4H2I',b,a-16)
            nt1,_,_,_,owner1,stamp1=struct.unpack_from('<4H2I',b,z+40)
            rows.append([h,i,a,z,owner,stamp,owner1,stamp1,d,tag])
assert not D
print(json.dumps(dict(counts=hist,rows=sorted(rows)),separators=(',',':')))
