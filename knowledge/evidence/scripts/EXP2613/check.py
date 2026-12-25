"""Check generic counted-string and logged time copies after a corroborated Header2 time."""
import sys,json,lzma,base64,subprocess,struct
from hashlib import sha256
from datetime import datetime
from collections import Counter,defaultdict
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP210'));from header_logs import read,string
mode=sys.argv[4]
P=base64.b64decode(sys.argv[5]) if len(sys.argv)>5 else (S/f'EXP2597/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={"original":"217772455d1234bced0a4648d8f2011385b1c0b4a31dc19d7c6d22676b256a38","net":"74adef5ddb74e177653016972da18a94da24be6c20e904f34f7782b4e026e584"}[mode]
W={(r[0],r[1]):r for r in json.loads(lzma.decompress(P))['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"



p=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps({'rows':[[h]for h,i in W]}),'original'],stdout=subprocess.PIPE)
C=Counter();by=Counter();tcount=Counter();scount=Counter();rows=[];refused=[];states=[];checked=[]
wide=bytes.fromhex('fffeff')
for line in p.stdout:
 h,c,rr,H=json.loads(line)
 for i,n,v in rr:
  if not n.endswith('Header2')or(h,i)not in W:continue
  h0,i0,c0,length,hs,at,w,exp,fields=W.pop((h,i));b=base64.b64decode(v)
  assert c0==c and len(b)==length and sha256(b).hexdigest()==hs and length-at-4==w
  a=at+4;z=length
  C['scopes']+=1;by[w]+=1
  try:end,log_end,logs,ranges=read(b,c)
  except (AssertionError,IndexError,UnicodeError,struct.error,ValueError):
   C['logRefused']+=1;continue
  assert end<=at
  C['logRead']+=1;C['tailBytes']+=w
  checked.append([h,i,c,length,hs,at,w,exp,end,log_end])
  times=defaultdict(set)
  for l,r,k in ranges:
   if k=='stampSeconds' and r-l==4:
    v=struct.unpack_from('<I',b,l)[0]
    if v:times[v].add('log')
  for v,t,created,day in H:
   if t:times[int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())].add('history')
  target=struct.unpack_from('<I',b,at)[0]
  for x in range(a,z-3):
   C['timeTests']+=1
   v=struct.unpack_from('<I',b,x)[0]
   if v and v in times:
    C['timeMatches']+=1;tcount[w,x-a,','.join(sorted(times[v])),v==target]+=1;rows.append([h,i,c,a,z,x,x+4,'time',sorted(times[v]),v==target])
  src=defaultdict(list)
  for l,r,k in ranges:
   if k not in ('string','eventName','featureName','fileDefinitionString') or b[l:l+3]!=wide:continue
   q,t0=string(b,l)
   if q==r and t0:src[b[l:r]].append([l,r,k])
  for x in range(a,z-3):
   C['widePrefixTests']+=1
   if b[x:x+3]!=wide:continue
   try:r,t0=string(b,x)
   except (AssertionError,IndexError,UnicodeError,struct.error,ValueError):C['stringRefused']+=1;continue
   if not r<=z:continue
   C['boundedStrings']+=1
   if not t0:C['emptyString']+=1;scount[w,x-a,r-x,'empty']+=1;continue
   C['nonemptyStrings']+=1
   if b[x:r] in src:
    C['stringMatches']+=1;scount[w,x-a,r-x,'source']+=1;rows.append([h,i,c,a,z,x,r,'string',src[b[x:r]]])
assert p.wait()==0 and not W
print(json.dumps(dict(counts=C,byWidth=by,timeCounts=[[*k,n]for k,n in sorted(tcount.items())],stringCounts=[[*k,n]for k,n in sorted(scount.items())],rows=sorted(rows),checked=sorted(checked)),sort_keys=True,separators=(',',':')))
