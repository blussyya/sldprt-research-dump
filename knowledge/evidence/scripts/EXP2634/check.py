"""Check exact repeated metadata bridge-prefix bytes in other bounded CusProps frames."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=[base64.b64decode(v)for v in json.loads(''.join(raw))]
else:P=[(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in(2600,2625)]
assert tuple(sha256(b).hexdigest()for b in P)=={
    'original':('55bbcab9d8a52bdb77a5f0b44351ba0f59f31c3fd6a2f1dee9adeb9e2a499e46','62e3528d1aad487ac67650b57e499e090a3c3662e9591ba8cd83f315a71c3e06'),
    'net':('99b633f75a470b30bc7190b59f9ebdd83e15a9a6090cbc9ced89a2ff675e77c0','e33d39cc8fbc512364beaa0aef5fe997012908af9c61c37589c7f6fb71feb120')
}[mode]
A,B=[json.loads(lzma.decompress(b))for b in P];W=collections.defaultdict(list)
for h,i,c,n,hs,a,z,fs,k in A['rows']:W[h].append([2600,i,c,n,hs,a,z,fs,k])
for h,i,c,n,hs,a,z,k,fs,suffix in B['rows']:W[h].append([2625,i,c,n,hs,a,z,fs,suffix])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def counted(b,p,end):
    if p<0 or p+4>end or b[p:p+3]!=bytes.fromhex('fffeff')or b[p+3]==255:return None
    z=p+4+2*b[p+3]
    return z if z<=end else None
def literal(s):return b'\xff\xff\x01\x00'+struct.pack('<H',len(s))+s.encode('ascii')
EX=literal('moCusPropMassPropEle_c');PAT=bytes.fromhex('ffffffff0100000000000000')
C=collections.Counter();rows=[];refused=[];shift=collections.Counter();by=collections.Counter()
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CusProps'));b=base64.b64decode(v)
    for source,ii,cc,n,hs,a,z,fs,width in W.pop(h):
        assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
        assert len(fs)==2 and fs[0][0]==a and fs[0][1]==fs[1][0]
        assert b[a-4:a]==bytes(4)and all(counted(b,x,z)==y for x,y in fs)
        q=fs[-1][1];assert z-q==width and width>=12
        C[str(source)+'Frames']+=1
        if EX in b[a:z]:
            C[str(source)+'ExcludedPhysicalLiteral']+=1;continue
        C[str(source)+'Eligible']+=1
        if b[q:q+12]!=PAT:refused.append([h,i,c,source,a,z,q,width]);continue
        C[str(source)+'ExactPattern']+=1;by[source,c]+=1
        for dx in(-4,-2,2,4):
            C[str(source)+'ShiftTests']+=1;shift[source,dx]+=b[q+dx:q+dx+12]==PAT
        rows.append([h,i,c,n,hs,source,a,z,q,q+12])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,byCode=[[s,c,n]for(s,c),n in sorted(by.items())],shifted=[[s,d,n]for(s,d),n in sorted(shift.items())],rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
