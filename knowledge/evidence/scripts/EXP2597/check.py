"""Check Original-derived zero runs after a corroborated header time word."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('reader','fixtures','mode','tail','late'):P.add_argument(k)
p=P.parse_args()
if p.tail==p.late=='-':
 lines=[]
 for l in sys.stdin:
  if l.strip()=='END':break
  lines.append(l.strip())
 raw=[base64.b64decode(x)for x in json.loads(''.join(lines))]
else:raw=[Path(x).read_bytes()for x in(p.tail,p.late)]
pins={'original':('4c8b549dc411e874dcd5cb168a54bf83a2ff2e102a0905fa7505511c1116c2a1','320ed2a2e7525dc9ede771ad66eac7ef3c18a341d1e7233661a98d8579440efa'),'net':('920a09795c7117d6e426ab4e550980fc07edfb47101eccb0fdd75ef77f3104e6','eddba20664882f56a2fb6be0985977715def03039e56d4c17446b4473f378e19')}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
T,L=[json.loads(lzma.decompress(x))for x in raw]
W={}
types={'log','history','xmlCreated','xmlModified'}
for h,i,c,tail,end,n,at,v,*_ in T['rows']:
 if types.intersection(v):
  assert (h,i)not in W;W[h,i]=(c,n,at,2529)
for h,i,c,a,z,n,pair,fields,*_ in L['rows']:
 for l,r,k,v in fields:
  if k=='headerTail.corroboratedUnixSecondsLE32'and types.intersection(v):
   assert r==l+4 and(h,i)not in W;W[h,i]=(c,n,l,2530)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();zeros=collections.defaultdict(collections.Counter);passes=collections.Counter();rows=[];runs={"2":[],"4":[[2,4]],"94":[[0,10],[11,20]],"96":[[2,12]],"108":[[2,12]],"112":[[2,12]],"134":[[0,10]],"136":[[2,12],[13,22]],"138":[[0,10]],"140":[[2,12]],"172":[[2,12]],"174":[[0,10]],"176":[[2,12]]}
for l in proc.stdout:
 h,c,rr,H=json.loads(l)
 for i,n,v in rr:
  if not n.endswith('Header2')or(h,i)not in W:continue
  c0,n0,at,exp=W.pop((h,i));b=base64.b64decode(v);assert(c,len(b))==(c0,n0)
  a=at+4;w=len(b)-a
  assert w>=0
  C['scopes']+=1;by[w]+=1
  for k,x in enumerate(b[a:a+min(w,32)]):zeros[w][k]+=x==0
  rr0=[]
  for l0,r0 in runs.get(str(w),[]):
   assert 0<=l0<r0<=min(w,32)
   ok=b[a+l0:a+r0]==bytes(r0-l0);passes[w,l0,r0]+=ok;C['runTests']+=1;C['runMatches']+=ok;rr0.append([l0,r0,ok])
  rows.append([h,i,c,len(b),sha256(b).hexdigest(),at,w,exp,rr0])
assert proc.wait()==0 and not W
if p.mode=='original':
 derived={}
 for w,n in sorted(by.items()):
  zz=[k for k in range(min(w,32))if zeros[w][k]==n];rr=[]
  for k in zz:
   if rr and k==rr[-1][1]:rr[-1][1]+=1
   else:rr.append([k,k+1])
  if w==4:assert rr==[[2,4]];derived[str(w)]=rr
  else:derived[str(w)]=[[l,r]for l,r in rr if r-l>=4]
 assert derived==runs
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,byWidth=by,runPasses=[[w,l,r,n,by[w]]for(w,l,r),n in sorted(passes.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
