"""Check opaque bytes between two independently bounded external document records."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P,Q=[base64.b64decode(v)for v in json.loads(''.join(raw))]
else:
    P=(S/f'EXP2567/{mode}.json.xz').read_bytes()
    Q=(S/f'EXP2568/{mode}.json.xz').read_bytes()
assert (sha256(P).hexdigest(),sha256(Q).hexdigest())=={'original':('032d8c5d3c6f9d3784d2ebe2ef2c882a136d3973a4d645458536b7be836b9a2d','22375747b9f24efb2ceb4cfdb3f8caec03bcc4b1b51eaa9c7a287f6873950b88'),'net':('bc8820d0e5a3f76a1525595ab1b01b711aee6f0ae6bae843e806b96af4e0ff0a','2d0136b7c8ae357079a013d1704650ccbd69233ad211a5668078d7303b738bbd')}[mode]
R={r[0]:r[1:]for r in json.loads(lzma.decompress(P))['rows']};W={r[0]:r[1:]for r in json.loads(lzma.decompress(Q))['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
node=node.replace('CMgr|CMgrHdr2','Header2').replace('CMgr$/i','Header2$/i')
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();groups=collections.defaultdict(collections.Counter);zero=collections.defaultdict(list);rows=[];shift=collections.Counter();refused=[];maskShift=collections.Counter()
EMPTY=bytes.fromhex('fffeff00')
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def extent(b,a,z):
    if not(0<=a<a+4<=z<=len(b))or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
    e=a+4+2*b[a+3]
    return e if e<=z else None
def runs(bits):
    out=[]
    for i,v in enumerate(bits):
        if not v:continue
        if out and out[-1][1]==i:out[-1][1]+=1
        else:out.append([i,i+1])
    return out
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('Header2'));b=base64.b64decode(v)
    cc,ii,a,bound,stop,x,y,lo,hi,_=R[h]
    c2,i2,a2,bound2,x2,y2,lo2,hi2,start,inline,k,z,stamp,extIndex,handle,decl,fields=W.pop(h)
    assert(c,i,a,bound,x,y,lo,hi)==(cc,ii,a2,bound2,x2,y2,lo2,hi2)==(c2,i2,a2,bound2,x2,y2,lo2,hi2)
    assert 0<=a<stop<=x-4<x<y<lo<hi<=bound<=len(b)and u16(b,x-4)==(0x8000|extIndex)and u16(b,x-2)==(0x8000|handle)
    assert fields==[[x-4,x-2,'moExtObjectClassTagLocalMatchLE16']] and extent(b,x,y)==y and extent(b,lo,hi)==hi
    ends=[u for u in range(max(a,stop-512),stop-3)if extent(b,u,stop)==stop]
    if len(ends)!=1:
        refused.append([h,i,c,stop,x-4,len(ends)]);continue
    q=ends[0];assert string(b,q)[0]==stop
    raw=b[stop:x-4];w=len(raw);d=sha256(raw).hexdigest()
    C['windows']+=1;C['bytes']+=w;groups[w][d]+=1;zero[w].append([x==0 for x in raw])
    fields=[];kind=None
    if w==16:
        fields=[(5,8,'zero'),(14,16,'zero')];kind='width16'
    elif w==20:
        fields=[(4,8,'zero'),(12,16,'zero'),(18,20,'zero')];kind='width20'
    elif w>24 and raw[-20:-16]==EMPTY:
        fields=[(5,8,'zero'),(w-20,w-16,'emptyCString'),(w-11,w-8,'zero'),(w-2,w,'zero')];kind='terminal16'
    elif w>28 and raw[-24:-20]==EMPTY:
        fields=[(5,8,'zero'),(w-24,w-20,'emptyCString'),(w-16,w-12,'zero'),(w-8,w-4,'zero'),(w-2,w,'zero')];kind='terminal20'
    else:
        refused.append([h,i,c,stop,x-4,'terminalFrame']);continue
    if not all(raw[u:v]==(EMPTY if k=='emptyCString'else bytes(v-u))for u,v,k in fields):
        refused.append([h,i,c,stop,x-4,'mask']);continue
    C[kind]+=1
    for u,v,k in fields:
        if k=='emptyCString':assert string(b,stop+u)==(stop+v,'')
    for dx in(-4,-2,2,4):
        C['maskShiftTests']+=1;maskShift[kind,dx]+=all(b[stop+u+dx:stop+v+dx]==(EMPTY if k=='emptyCString'else bytes(v-u))for u,v,k in fields)
    rows.append([h,i,c,len(b),sha256(b).hexdigest(),q,stop,x-4,d,kind,[list(t)for t in fields]])
    for dx in(-4,-2,2,4):
        C['shiftTests']+=1;shift[w,dx]+=b[stop+dx:x-4+dx]==raw
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,groups=[[w,sorted(g.items()),runs([all(v[i]for v in zero[w])for i in range(w)])]for w,g in sorted(groups.items())],shifted=[[w,dx,n]for(w,dx),n in sorted(shift.items())],maskShifted=[[k,dx,n]for(k,dx),n in sorted(maskShift.items())],rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
