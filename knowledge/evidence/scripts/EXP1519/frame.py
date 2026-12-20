"""Parse the paired placement frame without opening other logical streams."""
import math
import re
import struct
import zlib

def vec(b,q):
    return struct.unpack_from('<3d',b,q)

def extract(raw,spans,i,size):
    chunks=[]
    for a,z,k,*rest in spans:
        if not rest or rest[0]!=i:continue
        if k=='deflate':chunks.append((0,zlib.decompress(raw[a:z],-15)))
        elif k in ('stream','miniStream'):chunks.append((rest[1],raw[a:z]))
    b=bytearray()
    for p,x in sorted(chunks):
        assert len(b)==p
        b.extend(x)
    assert len(b)==size
    return b

UNIT=struct.pack('<2d',1,-1)
SENT=struct.pack('<2d',1e100,1e100)
def payload(b,a,z):
    if b[z+22:z+38]!=SENT:return []
    name=struct.unpack_from('<4H2I',b,a-16)
    if not (0x8000<=name[0]<0xffff and name[1]==0 and 720000000<=name[5]<=2200000000):return []
    if struct.unpack_from('<4H2I',b,z+40)!=name:return []
    word=struct.unpack_from('<i',b,a)[0]
    if word<0 or word>4096:return []
    ps=[]
    for m in re.finditer(re.escape(UNIT),b[a:z]):
        q=a+m.end()
        if q-24<a or q+56>z:continue
        u=vec(b,q+24);p=vec(b,q)
        if not (all(math.isfinite(x) and abs(x)<=10 for x in p+u)and
          abs(math.hypot(*u)-1)<=1e-12):continue
        ps.append(q)
    return [(x,y,name[4],name[5],word) for j,x in enumerate(ps)for y in ps[j+1:]
            if y-x>=80 and b[x-24:x+56]==b[y-24:y+56]]

