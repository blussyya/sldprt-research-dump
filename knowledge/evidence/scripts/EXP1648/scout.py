"""Find exact font-like records skipped inside known settings gaps."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib,json,lzma,re,struct,sys,zlib,math

S,root,scope=map(Path,sys.argv[1:])
atlas=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
groups=defaultdict(lambda:defaultdict(list))
for h,i,c,a,z in json.loads(scope.read_text())['rows']:
    groups[h][i].append((a,z))
pat=struct.pack('<4d',1,0,0,1)
tag=bytes.fromhex('fffeff')
decl=re.compile(rb'\xff\xff[\x01-\x08]\x00([\x05-\x48])\x00([A-Za-z][A-Za-z0-9_]+)')
def read(raw,ex,i,size):
    chunks=[]
    for a,z,k,*r in ex:
        if not r or r[0]!=i:continue
        if k=='deflate':
            chunks.append((0,zlib.decompress(raw[a:z],-15)))
        elif k in ('stream','miniStream'):
            chunks.append((r[1],raw[a:z]))
    data=bytearray()
    for a,b in sorted(chunks):
        assert a==len(data);data.extend(b)
    assert len(data)==size
    return data

counts=Counter();records=[];lengths=Counter()
for f in root.rglob('*'):
    if f.suffix.lower()!='.sldprt' or 'not-a-part'in f.parts:continue
    raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
    tabs=groups.pop(h,None)
    if tabs is None:continue
    c,_,_,spans,table=atlas[h]
    for i,rs in tabs.items():
        fam,sz,_=table[i];assert fam=='Config-N'
        b=read(raw,spans,i,sz)
        for a,z in rs:
            data=b[a:z]
            d=z-a
            counts['range']+=1
            lengths[d]+=1
            for p in (m.start()for m in re.finditer(re.escape(tag),data)):
                size=data[p+3]if p+4<=d else 0
                x=p+4+size*2
                if size==0 or x>d:continue
                try:s=data[p+4:x].decode('utf-16le')
                except UnicodeDecodeError:continue
                if not s.isprintable():continue
                counts['countedText']+=1
                if x+64>d:continue
                if data[x+32:x+64]==pat:
                    zlen=68 if c>=17000 else 64
                    if x+zlen>d:continue
                    b0,w0,w1,w2,w3,b1=struct.unpack_from('<d4Id',data,x)
                    if not (math.isfinite(b0)and math.isfinite(b1)):continue
                    shape=['zero'if b0==0 else 'default'if b0==-1 else 'positive'if 1e-7<=b0<=1 else 'other',w0,w1,w2,w3,b1]
                    records.append([h,i,c,a,z,a+p,a+x,d,shape])
                    counts['fontFrame']+=1
                    counts['breakHeightGuard']+=b0!= -1 and not 1e-7<=b0<=1
            for m in decl.finditer(data):
                if len(m[2])>=m[1][0]:counts['literal '+m[2][:m[1][0]].decode()]+=1
assert not groups
print(json.dumps(dict(counts=counts,widths=lengths,rows=sorted(records)),sort_keys=True,separators=(',',':')))
