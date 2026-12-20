"""Find paired plane-like tuples in a bounded topology transition."""
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys
from collections import defaultdict

from frame import extract,payload
S,ROOT,CENSUS=map(Path,sys.argv[1:])
A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
family=next(x for x in json.loads(CENSUS.read_text())if (x['left'],x['right'])==(
    'copiedNamingLink.savedSecond','topologyReference.shortTag'))
D=defaultdict(lambda:defaultdict(list))
for h,i,c,a,z in family['rows']:D[h][i].append((a,z))
rows=[]
for p in sorted(ROOT.rglob('*')):
    if p.suffix.lower()!='.sldprt' or 'not-a-part'in p.parts or '.git'in p.parts:continue
    r=p.read_bytes();h=hashlib.sha256(r).hexdigest();scope=D.pop(h,None)
    if not scope:continue
    c,_,_,spans,tab=A[h]
    for i,rr in scope.items():
        b=extract(r,spans,i,tab[i][1]);d=hashlib.sha256(b).hexdigest()
        for a,z in rr:
            for x,y,owner,stamp,word in payload(b,a,z):
                rows.append([h,i,c,a,z,owner,stamp,[word],[x,y],d])
assert not D
print(json.dumps(sorted(rows),separators=(',',':')))
