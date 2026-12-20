"""Select the long named-face transition without opening mesh streams."""
from collections import defaultdict
import hashlib
import importlib.util
import json
import lzma
from pathlib import Path
import struct
import sys

S,ROOT,CENSUS=map(Path,sys.argv[1:4])
sub={(r[0],r[1],r[3],r[4]) for r in json.load(open(sys.argv[4]))['rows']}
sys.path.insert(0,str((S/'EXP1519').resolve()))
from frame import extract
a=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
P=next(r for r in json.loads(CENSUS.read_text()) if
       (r['left'],r['right'])==('checkedCopiedName.nativeWord7','topologyComponent.innerTag'))
scope=defaultdict(lambda:defaultdict(list))
for h,i,c,x,z in P['rows']:
    if (h,i,x,z) in sub:scope[h][i].append((x,z))
proof={(d,i,x):(t,n,words,hits) for d,i,x,t,n,words,hits in
       json.loads(lzma.decompress((S/'EXP1160/original-copied-native-words.json.xz').read_bytes()))}
rows=[]
for f in sorted(ROOT.rglob('*')):
    if f.suffix.lower()!='.sldprt' or 'not-a-part'in f.parts or '.git'in f.parts:continue
    raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest();ss=scope.pop(h,None)
    if not ss:continue
    c,_,_,spans,tab=a[h]
    for i,rr in ss.items():
        assert tab[i][0]=='Config-N-ResolvedFeatures'
        b=extract(raw,spans,i,tab[i][1]);d=hashlib.sha256(b).hexdigest()
        for x,z in rr:
            t,n,w,ns=proof[h[:8],i,x-12]
            assert t==83 and n==3 and list(struct.unpack_from('<3i',b,x-12))==w
            owner,stamp=struct.unpack_from('<2I',b,x-20)
            if any(y<0 for y in w[:1]):raise ValueError(w)
            rows.append([h,i,c,x,z,owner,stamp,w,ns,d])
assert not scope
print(json.dumps(sorted(rows),separators=(',',':')))
