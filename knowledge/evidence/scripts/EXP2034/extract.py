from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma
from pathlib import Path
from struct import unpack_from
import sys

s,m,scope=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
mode=m
g=defaultdict(dict)
for h,i,c,a,*z in json.loads(scope.read_bytes())['rows']:
    g[h].setdefault(i,[]).append((c,a,*z))
pins={(q[0],q[1],q[2]+4*q[4]):q for q in json.load(lzma.open(s/f'EXP1160/{mode}-copied-native-words.json.xz')) if q[4]==3}
d=Counter(); rows=[]
M=bytes.fromhex('7dc39425ad49b254')*2
for line in sys.stdin:
    h,c,ss=json.loads(line); wanted=g.pop(h)
    for i,name,oid in ss:
        if i not in wanted:continue
        b=b64decode(oid);cf=int(name.split('Config-')[-1].split('-')[0]);dg=sha256(b).hexdigest()
        for cut in wanted.pop(i):
            cc,a,*given=cut;z=a+44
            assert cc is None or c==cc
            if given: assert given[0]==z
            p=pins[h[:8],i,a][2]
            assert list(unpack_from('<3i',b,p))==pins[h[:8],i,a][5]
            d['typedLeft']+=1
            if z+40>len(b) or b[z+22:z+38]!=M or b[z+38:z+40]!=bytes(2):continue
            t,a1,a2,n=unpack_from('<HIII',b,z)
            if not(0x8000<=t<0xffff and (a1,a2)in((1,0),(0xffffffff,0xffffffff))and 1<=n<=4096):continue
            d['nextFenceAt44']+=1
            if b[z-4:z]!=bytes(4):continue
            d['footerZero']+=1
            if b[a:a+16]!=b[a+20:a+36]:continue
            d['samePrefix']+=1
            t0,ctx,fr,doc,fo,ts,w=unpack_from('<4H3I',b,a)
            if not(0x8000<=t0<0xffff and ctx==0 and 0x8000<=fr<0xffff and 0<doc<0x7fff and fo and ts):
                continue
            if (w,unpack_from('<I',b,a+36)[0])!=(1,2):continue
            d['pairedWordsOneTwo']+=1
            rows.append([h,i,c,cf,a,z,dg])
    assert not wanted
assert not g
print(json.dumps(dict(counts=d,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
