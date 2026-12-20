"""Read three bounded component-list strides before a release word."""
import base64
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,lzma,re,struct,sys,zlib

u16=struct.Struct('<H')
u32=struct.Struct('<I')
U=lambda x,p:u16.unpack_from(x,p)[0]
I=lambda x,p:u32.unpack_from(x,p)[0]
release=bytes.fromhex('ffff000003ffffffff00000000000080bf')
H=re.compile(rb'([\x00-\xff][\x80-\xfe])\x04\x00([\x00-\xff][\x80-\xfe])([\x00-\xff][\x80-\xfe])\x02\x00')
def check(b,m,z,w,footer):
    p=m.start()+4;end=p+4*w
    if end+footer!=z or p<16:return
    tag=U(b,p-4)
    shortref=b[p-4:p-2]
    prefix=m[2]+m[3]+b'\x02\x00'
    if b[end:end+8]!=2*(shortref+b'\0\0'):return
    if footer==48 and b[end:end+12]!=3*(shortref+b'\0\0'):return
    atom=I(b,p+11)
    if not 0<atom<2**20:return
    f=b[p+6:p+11]
    if f not in (bytes(5),bytes.fromhex('0000400000')):return
    if b[p+19:p+47]!=bytes(28):return
    if b[p+47:p+63]!=bytes([255])*16:return
    prev=b[p:p+w]
    out=[]
    for j in range(p,end,w):
        u=j+w-64
        if b[j:j+6]!=prefix or I(b,j+11)!=atom:return
        if b[j:u]!=prev[:w-64] or b[u+2:j+w]!=prev[w-62:]:return
        k=U(b,u)
        if not 0<k<0x8000:return
        out.append([j,k])
    if len({x for _,x in out})!=4:return
    return dict(start=p,listAt=p-4,end=end,width=w,atom=atom,releaseMarker=z,footer=footer,
                tag=tag,rows=out,sourceOther=I(b,p+15))
cases=((136,48),(144,26),(144,48),(148,48))
counts=Counter()
rows=[]
def feed(h,i,c,b,window=None):
    d=sha256(b).hexdigest()
    counts['streams']+=1
    expected=None if window is None else [(a,z-31)for a,z in window]
    for m in re.finditer(re.escape(release),b):
        z=m.start()
        if z+35>len(b) or I(b,z+31)!=c or expected is not None and not any(e==z for a,e in expected):continue
        counts['anchors']+=1
        out=[]
        for w,f in cases:
            p=z-w*4-f-4
            if p<0 or expected is not None and not any(a<=p<e==z for a,e in expected):continue
            x=H.match(b,p)
            if x is None:continue
            r=check(b,x,z,w,f)
            if r:out.append(r)
        if out:
            counts['pairedAnchors']+=1
            assert len(out)==1
            q=out[0];counts['width:'+str(q['width'])]+=1
            names=[]
            for p in range(max(0,q['listAt']-190),q['listAt']-15,1):
                t,ctx,r,doc,owner,stamp=struct.unpack_from('<4H2I',b,p)
                if 0x8000<=t<0xffff and 0x8000<=r<0xffff and 0<=ctx<=2 and 0<doc<0x7fff and 0<owner<10000 and 940000000<stamp<2200000000:
                    names.append([p,owner,stamp,ctx,[struct.unpack_from('<i',b,p+16+j*4)[0]for j in range(3)]])
            q.update(file=h,stream=i,code=c,sha=d,names=names)
            rows.append(q)
if sys.argv[1]=='net':
    for l in sys.stdin:
        h,i,c,bs=json.loads(l)
        feed(h,i,c,base64.b64decode(bs))
else:
    S,root,scope=map(Path,sys.argv[2:])
    Atlas=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    W=defaultdict(lambda:defaultdict(list))
    for q in json.loads(scope.read_text())['rows']:
        W[q['file']][q['stream']].append((q['listAt'],q['releaseMarker']+31))

    def extract(raw,spans,stream,size):
        chunks=[]
        for a,z,kind,*v in spans:
            if not v or v[0]!=stream:continue
            if kind=='deflate':
                chunks.append((0,zlib.decompress(raw[a:z],-15)))
            elif kind in ('stream','miniStream'):
                chunks.append((v[1],raw[a:z]))
        data=bytearray()
        for a,b in sorted(chunks):
            assert a==len(data)
            data.extend(b)
        assert len(data)==size
        return data

    for file in sorted(root.rglob('*')):
        if file.suffix.lower()!='.sldprt' or 'not-a-part' in file.parts:continue
        raw=file.read_bytes();h=sha256(raw).hexdigest();g=W.pop(h,None)
        if not g:continue
        c,_,_,phys,r=Atlas[h]
        for i,rs in g.items():
            assert r[i][0]=='Config-N-ResolvedFeatures'
            feed(h,i,c,extract(raw,phys,i,r[i][1]),rs)
    assert not W
print(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['start']))),
                 sort_keys=True,separators=(',',':')))
