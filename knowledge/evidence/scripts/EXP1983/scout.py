from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,re,struct,sys,zlib

base,fixtures=map(Path,sys.argv[1:3])
atlas=json.load(lzma.open(base/"EXP186/atlas.json.xz"))
paths=base/"EXP1901"
expected={f:h for h,f in (line.split(maxsplit=1)for line in (paths/"SHA256SUMS").read_text().splitlines())}
rawProof=(paths/"original-proof.json").read_bytes()
assert sha256(rawProof).hexdigest()==expected["original-proof.json"]
proof=json.loads(rawProof)
need=defaultdict(lambda:defaultdict(list))
fences=defaultdict(list)
for h,i,c,a,z,dig,_l,_hint,_same,r in proof["scopes"]:
    fences[h,i].append((a,z))
    if not r or not r[2]:continue
    assert z-a==170 and r[1]==36 and len(r[2])==1
    src,l,end,n=r[2][0]
    assert n=="moFromEndSpec_c" and end-l==36
    need[h][i].append((c,a,z,dig,src,l,end,r[0]))
assert sum(len(v)for s in need.values()for v in s.values())==11 and len(need)==6

def u(b,p):
    return struct.unpack_from("<H",b,p)[0]
def tags(b,p,n=2):
    return [u(b,p+2*i)for i in range(n)]
decl=re.compile(rb"\xff\xff\x01\x00")
def near(b,a,z):
    out=[]
    for m in decl.finditer(b,a,z):
        src=m.start();length=u(b,src+4);name=b[src+6:src+6+length]
        if 4<=length<=48 and re.fullmatch(rb"(?:mo|uo|sg|su|dm)[A-Za-z0-9_]+",name):
            out.append((src,name.decode("ascii")))
    return out
rows=[]
for f in fixtures.rglob("*"):
    if f.suffix.lower()!=".sldprt" or {"not-a-part",".git"}&set(f.parts):continue
    raw=f.read_bytes();h=sha256(raw).hexdigest()
    if h not in need:continue
    for i,scopes in need.pop(h).items():
        chunks=[]
        for a,z,kind,*ctx in atlas[h][3]:
            if ctx and ctx[0]==i and kind in {"deflate","stream","miniStream"}:
                chunks.append((0 if kind=="deflate" else ctx[1],zlib.decompress(raw[a:z],-15) if kind=="deflate" else raw[a:z]))
        b=b"".join(x for _,x in sorted(chunks))
        for c,a,z,dig,start,l,end,copy in scopes:
            assert len(b)==atlas[h][4][i][1] and sha256(b).hexdigest()==dig
            body=b[l:end]; assert body==b[copy:copy+36] and b[start:l].endswith(b"moFromEndSpec_c")
            own=u(b,copy-2); nxt=tags(b,end); op=tags(b,z-2); assert 0x8000<=own<65535
            later=near(b,end,min(len(b),end+1024));earlier=near(b,max(0,start-1024),start)
            relative=[(q-start,n)for q,n in earlier+later]
            nearby=[]
            for q in range(end,min(end+256,len(b)-4)):
                if u(b,q)==own:
                    nearby.append(q-end)
            head=struct.unpack_from("<I",b,0)[0]
            def complete_start(q):
                e=q+38
                return e+7<=len(b) and all(32768<=x<65535 for x in tags(b,e)) and b[e+4:e+7]==bytes.fromhex("fffeff")
            matching=[]
            for m in re.finditer(re.escape(struct.pack("<H",own)+body),b):
                q=m.start()
                if complete_start(q):
                    matching.append(q)
            same=sorted(q for q in matching if q<start)
            displaced=sorted(q for q in (copy-6,copy-4,copy,copy+2) if complete_start(q) and b[q:q+38]==struct.pack("<H",own)+body)
            rows.append(dict(h=h,i=i,code=c,a=a,z=z,sourceClass=start,sourceBodyEnd=end,
                             firstLE32=head,tagBelowFirstLE32=(own&32767)<head,
                             verifiedFenceSameTagBodyBeforeLiteral=same,
                             verifiedFenceSameTagBodyTotal=len(matching),displacedTagBodyHits=displaced,
                             sameTagBodyLocations=[[q,[[u,v] for u,v in fences[h,i] if u<=q<q+38<=v]]for q in matching],
                             copiedTag=own,literalSuccessor=nxt,copySuccessor=op,
                             nearbyDeclarations=relative,copyTagWithin256AfterLiteral=nearby,
                             bodyNonzeroBytes=sum(bool(v)for v in body),sourceSHA256=dig))
assert not need
print(json.dumps(sorted(rows,key=lambda r:(r["h"],r["i"],r["a"])),sort_keys=True,separators=(",",":")))
