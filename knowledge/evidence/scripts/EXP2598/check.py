"""Check exact guarded name lead and trailer words for all witnessed CusProps names."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','lists'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
if p.names==p.lists=='-':
 lines=[]
 for l in sys.stdin:
  if l.strip()=='END':break
  lines.append(l.strip())
 raw=[base64.b64decode(x)for x in json.loads(''.join(lines))]
else:raw=[Path(x).read_bytes()for x in(p.names,p.lists)]
pins={'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'),'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925')}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
names,lists=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in names['rows']};extra=collections.defaultdict(dict)
for h,i,c,a,z,ids in lists['nameRows']:
 assert a not in dict(W[h][-1]);extra[h][a]=z
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();markers=collections.Counter();proof=[]
for l in proc.stdout:
 h,c,rr,H=json.loads(l)
 i,n,v=next(r for r in rr if r[1].endswith('CusProps'));b=base64.b64decode(v)
 _,ii,cc,length,hs,priorSpans,nameRows=W.pop(h)
 assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hs)
 C['checkedStreams']+=1;ends=dict(nameRows)|extra[h]
 assert len(ends)==len(nameRows)+len(extra[h])
 fields=[]
 for a,z in sorted(ends.items()):
  assert 4<=a<z and z+4<=len(b) and b[a:a+3]==bytes.fromhex('fffeff')
  marker=struct.unpack_from('<I',b,a-4)[0]
  assert marker in(9,11,41,43,73)and b[z:z+4]==bytes(4) and string(b,a)[0]==z
  C['names']+=1;C['documentNames']+=a not in extra[h];C['configurationNames']+=a in extra[h];markers[marker]+=1
  raw=b[a-4:z+4]
  for d in(-4,-2,2,4):
   C['shiftTests']+=1;C['shiftMatches']+=a-4+d>=0 and z+4+d<=len(b)and b[a-4+d:z+4+d]==raw
  fields.append([a,z,'configuration'if a in extra[h] else 'document'])
 if fields:proof.append([h,i,c,length,hs,fields]);by[c]+=1
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,byCode=by,markerCounts=markers,rows=sorted(proof)),sort_keys=True,separators=(',',':')))
