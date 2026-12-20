"""Find structural analogues of the guarded imported-face counted list."""
import base64
import hashlib
import json
import re
from collections import Counter
import struct
import sys

K=bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')
G=re.compile(r'[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}\Z')
counter=Counter()
rows=[]
for line in sys.stdin:
    h,i,c,txt,_=json.loads(line)
    b=base64.b64decode(txt)
    counter['scanned']+=1
    for m in re.finditer(re.escape(K),b):
        counter['markers']+=1
        p=m.start();q=p+16
        if p<12 or not b[p-4:p]==b'\0'*4:
            continue
        n=struct.unpack_from('<I',b,p-12)[0]
        if not 2<=n<=512 or q+2*n+100>len(b):
            continue
        end=q+2*n
        if b[q:q+2]!=b'\0\0' or b[end:end+10]!=b'\0'*10 or b[end+14:end+24]!=b'\0'*10 or b[end+24:end+28]!=bytes.fromhex('fffeff24'):
            continue
        try:s=b[end+28:end+100].decode('utf-16le')
        except UnicodeDecodeError:continue
        if not G.fullmatch(s):
            continue
        words=struct.unpack_from('<'+'H'*n,b,q)
        if not words[1] or any(x>=0x8000 for x in words):
            continue
        n0=[j for j,x in enumerate(words)if not x]
        counter['validFrame']+=1
        counter['twoOneFinLoopShape']+=n==5 and n0==[0,3]
        rows.append([h,i,c,q,n,n0,hashlib.sha256(b[q:end]).hexdigest()])
print(json.dumps(dict(counts=dict(counter),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
