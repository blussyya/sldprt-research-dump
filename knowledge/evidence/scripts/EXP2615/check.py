"""Check the timestamp position witnessed in earlier opaque external metadata bridges."""
import sys,json,lzma,base64,subprocess,struct
from hashlib import sha256
from collections import Counter,defaultdict
from datetime import datetime
from xml.etree import ElementTree as ET
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP210'));from header_logs import read,string
mode=sys.argv[4]
P=base64.b64decode(sys.argv[5]) if len(sys.argv)>5 else (S/f'EXP2614/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={"original":"9964193b5d0a5c53341a1491fe052d5b18e6c6aa64eba2f2ca1f3e1f9460de13","net":"14f27ccdfc096c33c989ac2aa2c131ef3d4bb29f786ce98f89735b9b4600499f"}[mode]
D=json.loads(lzma.decompress(P));Q=defaultdict(dict)
for h,i,c,n,hs,l,a,z,r,e,_ in D['rows']:Q[h][i,a,z]=[c,n,hs,l,r]
for h,i,c,n,hs,l,a,z,r,e,ids in D['equal']:
 for j in [i,*ids]:
  key=(j,a,z);value=[c,n,hs,l,r];assert key not in Q[h]or Q[h][key]==value;Q[h][key]=value
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|Config-\\d+-ModelHeader)|docProps\\/core\\.xml|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Map(JSON.parse(process.argv[3]).rows);\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const ix=new Set(wanted.get(h));const mgr=all.find((x,i)=>ix.has(i)&&appropriate.test(x.name));\n if(!mgr)continue;\n const saved=all.filter((x,i)=>appropriate.test(x.name)&&(ix.has(i)||/(?:^|\\/)History$/i.test(x.name)||x.name==='docProps/core.xml'));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"





W=Q
requests=[[h,sorted({k[0]for k in R})]for h,R in W.items()]
p=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps({'rows':requests}),'original'],stdout=subprocess.PIPE)
C=Counter();counts=Counter();rows=[];positives=[];shifts=Counter();zeros=Counter()
for line in p.stdout:
 h,c,rr,H=json.loads(line);history={int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())for v,t,created,day in H if t}
 values={i:(n,base64.b64decode(v))for i,n,v in rr};R=W.pop(h)
 core=[b for n,b in values.values()if n=='docProps/core.xml'];xml=defaultdict(set)
 if len(core)==1:
  assert b'<!DOCTYPE' not in core[0].upper()
  try:root=ET.fromstring(core[0])
  except ET.ParseError:root=None
  if root is not None:
   C['coreFiles']+=1
   for el in root.iter():
    k=el.tag.rsplit('}',1)[-1]
    if k not in ('created','modified')or not el.text:continue
    try:xml[k].add(int(datetime.fromisoformat(el.text.replace('Z','+00:00')).timestamp()))
    except ValueError:continue
 for (i,a,z),(c0,n,hs,l,r) in sorted(R.items()):
  name,b=values[i];assert c0==c and len(b)==n and sha256(b).hexdigest()==hs
  assert string(b,l)[0]==a and string(b,z)[0]==r and z-a==(18 if c>=14000 else 17)
  end,log_end,logs,ranges=read(b,c);assert end<=l
  logPos=defaultdict(list)
  for u,v,k in ranges:
   if k=='stampSeconds'and v-u==4:logPos[struct.unpack_from('<I',b,u)[0]].append([u,v])
  log=set(logPos)
  C['bridges']+=1;C['logRead']+=1
  v=struct.unpack_from('<I',b,a+2)[0];sources=sorted(k for k,ss in [('history',history),('log',log),('xmlCreated',xml['created']),('xmlModified',xml['modified'])]if v and v in ss)
  C['fixedTimeTests']+=1
  if sources:
   C['fixedTimeMatch']+=1;counts[c,','.join(sources)]+=1;positives.append([h,i,c,n,hs,a,z,a+2,a+6,sources,logPos.get(v,[]),sha256(core[0]).hexdigest()if len(core)==1 else None])
  for dx in(-4,-2,2,4):
   x=a+2+dx
   if x<a or x+4>z:continue
   C['shiftTests']+=1
   vv=struct.unpack_from('<I',b,x)[0];shifts[dx]+=vv!=0 and (vv in history or vv in log or vv in xml['created']or vv in xml['modified'])
  for u,v0 in ((0,1),(7,14)):
   C['zeroTests']+=1;zeros[z-a,u,v0]+=b[a+u:a+v0]==bytes(v0-u)
  rows.append([h,i,c,n,hs,a,z,sources])
assert p.wait()==0 and not W
print(json.dumps(dict(counts=C,byCode=[[c,s,n]for(c,s),n in sorted(counts.items())],shifted=shifts,zeroBands=[[w,a,z,n]for(w,a,z),n in sorted(zeros.items())],rows=sorted(rows),positive=sorted(positives)),sort_keys=True,separators=(',',':')))
