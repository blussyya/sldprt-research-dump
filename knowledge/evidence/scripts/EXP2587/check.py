"""Check the guarded unknown lead word in complete archived CusProps name lists."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','proof'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
sha={'original':'75904fab6fabe39bd6cb588f1471a33054410cec3fc8757a9668537229843ce3','net':'77c27e45bb659c766341d4e97d7b76f7d0ddc6a9e0a00d0b4f659700dd226062'}[p.mode]
raw=base64.b64decode(sys.stdin.buffer.read()) if p.proof=='-' else Path(p.proof).read_bytes()
assert sha256(raw).hexdigest()==sha
prior=json.loads(lzma.decompress(raw))
W={r[0]:r for r in prior['rows']}
assert len(W)==(28 if p.mode=='original' else 45)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
sys.path.insert(0,str(S/'EXP191'));from manager import string
def declaration(name):
 return b'\xff\xff\x01\x00'+struct.pack('<H',len(name))+name.encode('ascii')
L=declaration('moAdvCusPropList_c');A=declaration('moAdvCusProp_c');T=declaration('suObList');CUT=declaration('moCutListPropContainer_c')
def u32(b,a):return struct.unpack_from('<I',b,a)[0]
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
C=Counter();by=Counter();markers=Counter();rows=[]
for line in proc.stdout:
 h,c,raw,H=json.loads(line)
 if h not in W:continue
 i,n,v=next(r for r in raw if r[1].endswith('CusProps'));b=base64.b64decode(v)
 _,ii,cc,length,streamSha,listAt,begin,bound,count,starts,priorFields=W.pop(h)
 assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,streamSha)
 assert b[listAt:begin]==L and begin==listAt+len(L) and b[listAt-2-len(T):listAt-2]==T and u16(b,listAt-2)==1
 assert b[begin+2:begin+2+len(A)]==A and u16(b,begin)==count==len(starts) and count>=2
 assert bound==len(b) or b[bound:bound+len(CUT)]==CUT
 candidates=[]
 for a in range(begin,bound-3):
  if b[a:a+3]!=bytes.fromhex('fffeff')or a<8 or u32(b,a-4)not in(9,11,41,43,73):continue
  w=b[a+3]
  if not 1<=w<=254:continue
  z=a+4+2*w
  if z+4<=bound and b[z:z+4]==bytes(4):candidates.append(a)
 assert candidates==starts and [u32(b,a-8)for a in starts]==list(range(count))
 fields=[]
 for j,a in enumerate(starts):
  assert [a-8,a-4,'cusProps.checkedPropertyOrdinalLE32']in priorFields
  z,_=string(b,a);assert z==a+4+2*b[a+3] and z+4<=bound
  marker=u32(b,a-4);assert marker in (9,11,41,43,73)
  markers[marker]+=1
  fields.append([a-4,a,'cusProps.guardedNameLeadWordUnknownLE32'])
  for d in(-4,-2,2,4):
   C['shiftedTests']+=1
   pair=(u32(b,a-8+d)==j and u32(b,a-4+d)==marker)
   C['shiftedPairMatches']+=pair
   C['shiftedPairAndCStringMatches']+=pair and b[a+d:a+d+3]==bytes.fromhex('fffeff')
 assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
 assert all(not(a<v and u<z)for a,z,k in fields for u,v,_ in priorFields)
 C['archives']+=1;C['slots']+=count;by[c]+=1
 rows.append([h,i,c,length,streamSha,listAt,begin,bound,count,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=sha,counts=C,byCode=by,markerCounts=markers,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
