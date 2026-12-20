"""Check a literal from-end boundary before an indexed-name-shaped header."""
import base64
import collections
import json
import re
import struct
import sys

literal=struct.pack('<3H',65535,1,15)+b'moFromEndSpec_c'
word=lambda b,p:struct.unpack_from('<H',b,p)[0]
def follows(b,p):
    if p<0 or p+9>len(b):return False
    if not (0x8000<=word(b,p)<65535 and 0x8000<=word(b,p+2)<65535 and b[p+4:p+7]==b'\xff\xfe\xff'):return False
    n=b[p+7]
    if not 0<n<255 or p+8+2*n>len(b):return False
    try:return bool(b[p+8:p+8+2*n].decode('utf-16le').strip())
    except UnicodeError:return False
counts=collections.Counter()
rows=[]
for line in sys.stdin:
    h,i,c,data=json.loads(line);b=base64.b64decode(data)
    for m in re.finditer(re.escape(literal),b):
        counts['literals']+=1
        a,p=m.span()
        if a<134 or b[a-134:a-130]!=b'\xff\xfe\xff\0' or b[a-130:a-74]!=bytes(56):continue
        hits=[k for k in (32,34,36,38,40) if follows(b,p+k)]
        counts['leftGuard']+=1
        counts['nextWidths='+str(hits)]+=1
        if hits==[36]:rows.append([h,i,c,a,p,p+36])
print(json.dumps(dict(counts=counts,rows=sorted(rows)),separators=(',',':')))
