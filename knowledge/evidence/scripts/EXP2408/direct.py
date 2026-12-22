from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import sys
from zlib import crc32,decompress

P,Q=map(Path,sys.argv[1:3])
need=defaultdict(dict)
for row in json.loads(Q.read_bytes())['rows']:
    need[row['h']][row['n']]=row['rfSHA256']
SIG=b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
U=lambda b,a:unpack_from('<I',b,a)[0]
H=lambda b,a:unpack_from('<H',b,a)[0]
def direct_ole(b,target):
    sector=1<<H(b,30)
    assert sector in (512,4096) and H(b,28)==0xfffe
    end,free=0xfffffffe,0xffffffff
    def block(index):
        a=(index+1)*sector
        assert 0<=index and a+sector<=len(b)
        return b[a:a+sector]
    def ints(x):
        return unpack_from('<'+'I'*(len(x)//4),x)
    head,count=U(b,68),U(b,72)
    fat_blocks=[v for v in ints(b[76:512]) if v!=free]
    seen=set()
    for _ in range(count):
        assert head not in seen
        seen.add(head)
        x=ints(block(head))
        fat_blocks.extend(v for v in x[:-1] if v!=free)
        head=x[-1]
    assert head in (end,free)
    assert len(fat_blocks)==U(b,44) and len(fat_blocks)==len(set(fat_blocks))
    fat=tuple(q for i in fat_blocks for q in ints(block(i)))
    def chain(start):
        seen=set()
        while start!=end:
            assert start not in seen and start<len(fat)
            seen.add(start)
            yield block(start)
            start=fat[start]
    directory=b''.join(chain(U(b,48)))
    names={x.rsplit('/',1)[-1] for x in target}
    for off in range(0,len(directory),128):
        e=directory[off:off+128]
        if e[66]!=2:
            continue
        n=H(e,64)
        assert 2<=n<=64 and n%2==0
        name=e[:n-2].decode('utf-16le')
        if name not in names:
            continue
        f=next(t for t in target if t.rsplit('/',1)[-1]==name)
        n=unpack_from('<Q',e,120)[0]
        assert U(b,56)<=n<=len(b)
        payload=b''.join(chain(U(e,116)))[:n]
        assert len(payload)==n
        yield f,sha256(payload).hexdigest()
def direct_modern(b,target):
    k=b[7]&7
    decode=lambda v:((v<<k)|(v>>(8-k)))&255
    for mark in re.finditer(b'\x14\x00\x06\x00\x08\x00',b):
        a=mark.start()-4
        if a<8 or a+30>len(b):
            continue
        n=H(b,a+26)
        if not 12<=n<=128 or a+30+n>len(b):
            continue
        name=bytes(map(decode,b[a+30:a+30+n])).decode('latin-1')
        if name not in target:
            continue
        at=a+30+n+H(b,a+28)
        c,z=U(b,a+18),U(b,a+22)
        if not (0<c<=len(b)-at and 0<z<=64*1024**2):
            continue
        from zlib import error
        try:
            payload=decompress(b[at:at+c],-15)
        except error:
            continue
        if len(payload)==z and crc32(payload)==U(b,a+14):
            yield name,sha256(payload).hexdigest()

out=[]
for p in sorted(P.rglob('*')):
    if p.suffix.lower()!='.sldprt':
        continue
    b=p.read_bytes();h=sha256(b).hexdigest()
    q=need.pop(h,None)
    if not q:
        continue
    assert all(re.fullmatch(r'(?:Contents/)?Config-\d+-ResolvedFeatures',n,re.I) for n in q)
    ole=b.startswith(SIG)
    witnesses=defaultdict(list)
    for n,d in (direct_ole if ole else direct_modern)(b,q):
        witnesses[n].append(d)
    assert set(witnesses)==set(q)
    assert all(witnesses[n]==[d] for n,d in q.items())
    out.extend([h,n,d,'OLE sector chain' if ole else 'local DEFLATE header + CRC32'] for n,d in q.items())
assert not need
print(json.dumps(sorted(out),separators=(',',':')))
