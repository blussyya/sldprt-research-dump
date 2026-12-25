"""Compare empty-first literal CMgr strings with independently checked Header2 handle strings."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys,re
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','target','source'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
if p.target==p.source=='-':
 lines=[]
 for l in sys.stdin:
  if l.strip()=='END':break
  lines.append(l.strip())
 q=json.loads(''.join(lines));raw=[base64.b64decode(x)for x in q]
else:raw=[Path(p.target).read_bytes(),Path(p.source).read_bytes()]
pins={'original':('bbd2c3d8c9c13d818598d2e9f02ee0ada7418c9b9e1f22212e20da366ca98345','dd07d2d9b128f412318a62b3443d039f949d9c652023523c7897d8c51b85aaec'),'net':('8c642b5111b150fb54e9b67b9073ae7cf6259851e4a7a17a7f329f986bb0bbc4','97144ddd964e150ebf3cfdcd3c10a33ceb89696166181936da9efebb720041cb')}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
T,H=[json.loads(lzma.decompress(x))for x in raw]
targets=collections.defaultdict(list);sources={}
for h,i,c,n,hs,a,z,window,fields in T['rows']:
 if fields[2][1]-fields[2][0]==4:
  assert fields[3][1]-fields[3][0]>4
  targets[h].append([i,c,n,hs,fields[2],fields[3]])
for h,c,i,a,q,z,end,*_ in H['rows']:
 assert h not in sources;sources[h]=(c,i,q,z)
wanted=set(targets)|set(sources)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in sorted(wanted)])),'original'],stdout=subprocess.PIPE)
wide=bytes.fromhex('fffeff')
C=collections.Counter();sourceValues={};targetValues=[];shift=collections.Counter();rows=[];by=collections.Counter()
for l in proc.stdout:
 h,c,rr,H=json.loads(l)
 assert h in wanted;wanted.remove(h)
 d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr}
 if h in sources:
  cc,i,a,z=sources[h];assert cc==c
  ii,b=d['Header2'];assert ii==i and b[a:a+3]==wide and string(b,a)[0]==z
  C['typedHeaderStrings']+=1;sourceValues[h]=(i,a,z,b[a:z],sha256(b).hexdigest(),b)
 if h in targets:
  i,b=d['CMgr']
  for ii,cc,n,hs,first,second in targets[h]:
   assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
   a,z,_=first;l,r,_=second
   assert b[a:z]==wide+bytes(1)and b[l:l+3]==wide and string(b,l)[0]==r
   C['emptyFirstTargets']+=1
   targetValues.append((h,i,c,l,r,b[l:r],hs,b))
assert proc.wait()==0 and not wanted
byValue=collections.defaultdict(set)
for h,(_,_,_,v,_,_)in sourceValues.items():byValue[v].add(h)
for h,i,c,a,z,v,hs,b in targetValues:
 src=sourceValues.get(h);others=len(byValue[v]-{h})
 C['otherFileMatches']+=bool(others)
 if src is None: C['noSameFileWitness']+=1;continue
 C['sameFileWitness']+=1
 j,l,r,w,ss,s=src
 if v!=w:
  C['sameFileMismatch']+=1
  rows.append([h,i,c,a,z,hs,j,l,r,ss,False,others])
  continue
 C['exactSameFileCopy']+=1;C['sameFileCopyAlsoOtherFile']+=bool(others);by[c]+=1
 for d in(-4,-2,2,4):
  C['shiftTests']+=2
  shift['target'+str(d)]+=b[a+d:z+d]==w
  shift['source'+str(d)]+=s[l+d:r+d]==v
 rows.append([h,i,c,a,z,hs,j,l,r,ss,True,others])
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,byCode=by,shifted=shift,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
