"""Check exact initial byte runs in nonidentical Header2 and numbered metadata streams."""
import argparse,collections,json,lzma,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT]=process.argv.slice(1,3).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst scope=JSON.parse(process.argv[3]),mode=process.argv[4],known=new Set(scope);\nconst header=/^(?:Contents\\/)?(?:Header2|Config-\\d+-ModelHeader)$/i;\nconst history=/^(?:_MO_VERSION_\\d+\\/)?History$/i,seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((mode==='original'?!known.has(h):known.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const heads=all.filter(x=>header.test(x.name)),plain=heads.filter(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n const cfg=heads.filter(x=>/^(?:Contents\\/)?Config-\\d+-ModelHeader$/i.test(x.name));\n if(plain.length!==1||cfg.length===0)continue;\n function read(e){\n  assert(e&&(header.test(e.name)||history.test(e.name)));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const histories=all.filter(x=>history.test(x.name)),hm=new Map(histories.map(x=>[x.name,x]));\n const info=H.saved(all.map(x=>x.name),n=>read(hm.get(n))),code=info.version??info.history.at(-1)?.version;\n if(!code)continue;\n const h0=plain[0],b=read(h0),rows=[];\n for(const e of cfg){\n  const q=read(e),equal=q.equals(b);let common=0;const limit=Math.min(q.length,b.length);while(common<limit&&q[common]===b[common])++common;const prefixDigest=createHash('sha256').update(q.subarray(0,common)).digest('hex');assert(q.subarray(0,common).equals(b.subarray(0,common)));assert(common===limit||q[common]!==b[common]);\n  const number=Number(/Config-(\\d+)-ModelHeader/i.exec(e.name)[1]);\n  const digest=createHash('sha256').update(q).digest('hex');\n  rows.push([all.indexOf(e),number,q.length,digest,equal,common,prefixDigest]);\n }\n if(!process.stdout.write(JSON.stringify([h,code,all.indexOf(h0),b.length,createHash('sha256').update(b).digest('hex'),rows])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(sorted(A)),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();rows=[]
for line in proc.stdout:
 h,c,i,n,hs,rr=json.loads(line)
 if p.mode=='original':
  code,_,_,_,parts=A[h]
  assert code==c and parts[i][:2]==['Header2',n]
  assert all(parts[j][:2]==['Config-N-ModelHeader',m]for j,cfg,m,d,e,common,ph in rr)
 C['files']+=1;C['numberedStreams']+=len(rr)
 equal=[]
 for j,cfg,m,d,e,common,ph in rr:
  assert e==(n==m and hs==d)
  if e:equal.append([j,cfg])
  else:
   assert 0<=common<=min(n,m)
   C['nonidenticalPairs']+=1;C['nonidenticalPrefixBytes']+=common;C['nonidenticalPrefixAtLeast256']+=common>=256
   rows.append([h,c,i,n,hs,j,cfg,m,d,common,ph])
 C['matchingFiles']+=bool(equal);C['matchingPairs']+=len(equal);C['multipleMatchingNumbered']+=len(equal)>1
 C['sameLengthNotEqual']+=sum(n==m and not e for j,cfg,m,d,e,common,ph in rr)
 by[c,'files']+=1;by[c,'equal']+=len(equal)

assert proc.wait()==0
print(json.dumps(dict(counts=C,byCode=[[c,k,v]for(c,k),v in sorted(by.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
