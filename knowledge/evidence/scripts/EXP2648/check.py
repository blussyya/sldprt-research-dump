"""Compare the earlier CMgr prefix variant with its later checked clock prefix."""
import sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2646/{mode}.json.xz').read_bytes()
Q=(S/f'EXP1166/{mode}-cmgr-clocks.json.xz').read_bytes()
assert(sha256(P).hexdigest(),sha256(Q).hexdigest())=={'original':('ce70d39a6479a5b5718de34ae75418ea95b0cacb140b217adda2d38e0c4074ed','8b8131aacade1c9064477f229778f2c44435ef146d15ce3d17495e1332e3a9b2'),'net':('10bfbd690ef3e2980760956cd0f7bb137dbacd49f20db534f7d7902d9deea6cd','6dd14da6fd9eeb3822591fb8529596707839a658e1cfe6fc0988572784b8c269')}[mode]
G=collections.defaultdict(list)
for h,i,c,cfg,order,aa,p,t,copy,*_ in json.loads(lzma.decompress(Q)):
    if copy is not None:G[h,i,c,copy].append((p,t))
W=collections.defaultdict(list)
for h,i,c,n,hs,k,a,z,d,m,fields in json.loads(lzma.decompress(P))['rows']:
    if k=='second':W[h].append([i,c,n,hs,a,z,d,m])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];shift=collections.Counter()
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v)
    for ii,cc,n,hs,a,z,d,m in W.pop(h):
        assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)and z-a==18 and sha256(b[a:z]).hexdigest()==d
        earlier=a+46;assert earlier==z+28
        source=G[h[:8],i,c,earlier];assert len(source)==1
        p,t=source[0];assert p+46==t and t>earlier and b[earlier:earlier+8]==b[t:t+8]and b[t-4:t]==bytes([255])*4 and b[t+8:t+10]==bytes.fromhex('0200')
        raw=b[a:z];r=b[p:p+18]
        assert sha256(raw[:5]+raw[6:]).hexdigest()==m
        C['checked']+=1
        C['maskedMatch']+=raw[:5]+raw[6:]==r[:5]+r[6:]
        ok=raw==r;C['completeMatch']+=ok
        C['variantByteMatch']+=raw[5:6]==r[5:6]
        if not ok:refused.append([h,i,c,a,p,sha256(raw).hexdigest(),sha256(r).hexdigest()])
        for dx in(-4,-2,2,4):
            C['shiftTests']+=1;shift[dx]+=b[p+dx:p+18+dx]==raw
        rows.append([h,i,c,n,hs,a,z,p,t,ok,sha256(r).hexdigest()])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
