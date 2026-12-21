"""Look for the same guarded 218-byte frame without reusing local class ordinals."""
import base64
import json
from collections import Counter
import struct
import sys

word=struct.Struct('<I')
half=struct.Struct('<H')
anchor=bytes.fromhex('c7cfffffc7cfffffc7cfffff')
program=Counter()
out=[]
for line in sys.stdin:
    h,c,rs=json.loads(line)
    program['parts']+=1
    for i,n,v in rs:
        if not n.endswith('-ResolvedFeatures'):continue
        b=base64.b64decode(v)
        program['streams']+=1
        p=b.find(anchor)
        while p>=0:
            a=p-114
            p=b.find(anchor,p+1)
            z=a+218
            if a<16 or z+22>len(b):continue
            program['sentinels']+=1
            def small(x):return half.unpack_from(b,a+x)[0]
            def short(x):return 0x8000<=small(x)<0xffff
            def u(x):return word.unpack_from(b,a+x)[0]
            if not (all(short(x) for x in (-16,-12,154,180,214,216,218))
                and small(-14)==0 and small(154)==small(180) and u(4)==0xffffffff
                and u(20)==u(130)==c and small(220)==2
                and u(227)==u(231) and u(227)>0):continue
            out.append(dict(file=h,stream=i,code=c,start=a,end=z,streamSize=len(b)))
print(json.dumps(dict(counts=sorted(program.items()),rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['start']))),separators=(',',':')))
