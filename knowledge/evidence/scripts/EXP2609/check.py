"""Check the trailer adjoining independently copied literal document metadata strings."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys,re
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','copies','final','header'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
paths=(p.copies,p.final,p.header)
if all(x=='-'for x in paths):
 lines=[]
 for l in sys.stdin:
  if l.strip()=='END':break
  lines.append(l.strip())
 raw=[base64.b64decode(x)for x in json.loads(''.join(lines))]
else:raw=[Path(x).read_bytes()for x in paths]
pins={'original':('c9740c18f59f49ae05ef25499fbe1b06ab0bb00071b109028ffd9f03b9d870f2','808cf0eba00bebc361f90b0d755486b0e654e1391942ae51d245c0fe5d6fa7ed','dd07d2d9b128f412318a62b3443d039f949d9c652023523c7897d8c51b85aaec'),'net':('cf356b58928284fe9de4f7e3300ab22d2e535ba1bd09b598eab48e40ea4a594c','a33db6d748eb617fa81d061b1c1294bd5aa99f2bf19d835e61127c71ccdb449c','97144ddd964e150ebf3cfdcd3c10a33ceb89696166181936da9efebb720041cb')}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
copy,final,header=[json.loads(lzma.decompress(x))for x in raw]
H={(h,c,i,l,r):(stop,a,decl)for h,c,i,a,l,r,stop,slot,decl,*_ in header['rows']}
F=collections.defaultdict(list)
for h,i,c,n,hs,a,k,z,cid,q,nend,mh,hq,hend,hhs,window,other in final['rows']:F[h,i].append((a,k,z,window))
W=collections.defaultdict(list)
for h,i,c,a,z,hs,j,l,r,ss,equal,other in copy['rows']:
 if not equal:continue
 own=[x for x in F[h,i]if x[0]<a<z<=x[1]]
 W[h].append([i,c,a,z,hs,j,l,r,ss,H[h,c,j,l,r],own])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();shift=collections.Counter();rows=[];refused=[]
for line in proc.stdout:
 h,c,rr,H=json.loads(line);d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr}
 i,b=d['CMgr'];j,s=d['Header2']
 for ii,cc,a,z,hs,jj,l,r,ss,(stop,tagAt,decl),own in W.pop(h):
  assert (i,c,sha256(b).hexdigest(),j,sha256(s).hexdigest())==(ii,cc,hs,jj,ss)
  assert b[a:z]==s[l:r]and stop==r+3
  C['secondStringCopies']+=1
  assert tagAt+2==l and decl[1]<=tagAt
  firstEmpty=s[decl[1]:tagAt]==bytes.fromhex('fffeff00')
  sameTag=b[a-2:a]==s[tagAt:l]
  if len(own)!=1:
   C['noFinalNameWitness']+=1
   C['noFinalTrailerCopy']+=b[z:z+3]==s[r:stop]
   continue
  C['sourceFirstEmpty']+=firstEmpty;C['shortTagBitsEqual']+=sameTag
  start,k,end,window=own[0];assert z+3<=k and start<a
  C['bothMetadataWitnesses']+=1
  src=s[r:stop];dest=b[z:z+3]
  if src not in (bytes.fromhex('020000'),bytes.fromhex('030000')):
   refused.append([h,i,c,z,j,r,'sourceGuard']);continue
  C['sourceGuard']+=1
  if dest!=src:
   refused.append([h,i,c,z,j,r,'differentTrailer']);continue
  C['exactThreeByteCopy']+=1;by[c]+=1
  for dx in(-4,-2,2,4):
   C['shiftTests']+=2
   shift['source'+str(dx)]+=s[r+dx:stop+dx]==dest
   shift['target'+str(dx)]+=b[z+dx:z+3+dx]==src
  rows.append([h,i,c,len(b),hs,z,z+3,j,r,stop,ss,window,firstEmpty,sameTag])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,byCode=by,shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
