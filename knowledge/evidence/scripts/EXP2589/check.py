"""Check two zero bands between the first CMgr prefix string and History release."""
import json,sys,base64,lzma,subprocess,struct
from collections import Counter
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
mode=sys.argv[4]
if len(sys.argv)>5 and sys.argv[5]!='-':b0=Path(sys.argv[5]).read_bytes()
else:
 raw=[]
 for line in sys.stdin:
  if line.strip()=='END':break
  raw.append(line.strip())
 b0=base64.b64decode(''.join(raw))
assert sha256(b0).hexdigest()=={'original':'4eea7d1801dc5060979e0f0929916f1ffed23c805c3bb6f098a4df2dfa397c37','net':'e133ed80c3c5823de0e6b81ca063e33dbb6089364d26b9d3cd940d8d2ad2d6da'}[mode]
d=json.loads(lzma.decompress(b0));W={(r[0],r[1]):r for r in d['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
p=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps({'rows':[[h]for h,i in W]}),'original'],stdout=subprocess.PIPE)
C=Counter();by=Counter();proof=[];refused=[]
for line in p.stdout:
 h,c,rows,H=json.loads(line)
 for i,n,v in rows:
  if not n.endswith('CMgr')or(h,i)not in W:continue
  h0,i0,c0,z,hs,hh,cid,order,t,*_=W.pop((h,i));b=base64.b64decode(v)
  assert c0==c and sha256(b).hexdigest()==hs
  assert b.startswith(bytes.fromhex('ffff01001400')+b'moConfigurationMgr_c')and b[z:z+8]==b[t:t+8]and b[t-4:t]==bytes([255])*4
  assert b[z-50:z-46]==bytes.fromhex('fffeff00')and string(b,z-50)==(z-46,'')
  history=[base64.b64decode(raw)for j,n0,raw in rows if n0.rsplit('/',1)[-1]=='History']
  assert len(history)==1 and sha256(history[0]).hexdigest()==hh
  if z!=147:continue
  C['width147']+=1
  assert b[44:48]==bytes.fromhex('fffeff00')and string(b,44)==(48,'')
  if not H or struct.unpack_from('<I',b,79)[0]!=H[0][0]:
   C['releaseRefused']+=1;refused.append([h,i,c,z]);continue
  assert b[48:62]==bytes(14)and b[63:79]==bytes(16)and b[62]!=0
  C['scopes']+=1;by[z]+=1
  for d0 in(-4,-2,2,4):
   C['shiftedTests']+=1
   C['shiftedFencePairMatches']+=b[44+d0:48+d0]==bytes.fromhex('fffeff00')and struct.unpack_from('<I',b,79+d0)[0]==H[0][0]
  fields=[[48,62,'cmgrStart.zeroBandUnknown'],[63,79,'cmgrStart.zeroBandUnknown']]
  proof.append([h,i,c,len(b),hs,z,t,fields])
assert p.wait()==0 and not W
print(json.dumps(dict(counts=C,byWidth=by,priorProofSHA256=sha256(b0).hexdigest(),rows=sorted(proof),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
