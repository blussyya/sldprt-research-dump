"""Scan independent RF streams for the same paired name and plane tuple guards."""
from collections import Counter
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

from frame import SENT,payload
rows=[];streams=0;parts=set()
for line in sys.stdin:
    h,i,c,p=json.loads(line);b=base64.b64decode(p);streams+=1;parts.add(h)
    for m in re.finditer(re.escape(SENT),b):
        z=m.start()-22
        if z<40 or z+56>len(b) or b[z+38:z+40]!=bytes(2):continue
        t,f,g,n=struct.unpack_from('<HIII',b,z)
        if not(0x8000<=t<0xffff and (f,g)in((1,0),(0xffffffff,0xffffffff)) and 1<=n<=4096):continue
        name=b[z+40:z+56]
        for old in re.finditer(re.escape(name),b[max(0,z-1400):z]):
            a=max(0,z-1400)+old.end()
            if z-a<176:continue
            for x,y,owner,stamp,word in payload(b,a,z):
                rows.append([h,i,c,a,z,owner,stamp,[word],[x,y],hashlib.sha256(b).hexdigest()])
print(json.dumps(dict(parts=len(parts),streams=streams,rows=sorted(rows)),separators=(',',':')))
