"""Check complete literal CMgr external document class pairs and opaque string bounds."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys,re
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','windows'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import EXTERNAL,read,simple_name
sys.path.insert(0,str(S/'EXP191'));from manager import string
BAD=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
W=collections.defaultdict(list)
raw=base64.b64decode(sys.stdin.read())if p.windows=='-'else Path(p.windows).read_bytes()
windows=json.loads(lzma.decompress(raw))if p.mode=='original'else[]
for h,i,c,a,z,l,r,n in windows:W[h,i].append((c,a,z,n,l,r))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();proof=[];by=collections.Counter();refused=[];shift=collections.Counter()
wide=bytes.fromhex('fffeff')
handle=struct.pack('<3H',65535,1,len('moCStringHandle_c'))+b'moCStringHandle_c'
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr}
 if 'CMgr'not in d:continue
 i,b=d['CMgr']
 if p.mode=='original':bounds=W.pop((h,i),[])
 else:bounds=[(c,0,len(b),len(b),'<start>','<end>')]
 if not bounds:continue
 C['files']+=1
 for cc,A,Z,n,ll,rr in bounds:
  assert cc==c and n==len(b)
  C['windows']+=1
  for m in re.finditer(re.escape(EXTERNAL+handle),b[A:Z]):
   a=A+m.start();start=a+len(EXTERNAL);C['literalPairs']+=1
   for d0 in(-4,-2,2,4):
    C['classShiftTests']+=1;shift['class'+str(d0)]+=b[a+d0:start+len(handle)+d0]==EXTERNAL+handle
   try:handles,v,body,inline,k,stop,label=read(b,start,c)
   except BAD:refused.append([h,i,c,a,'shape']);continue
   if stop>Z or len(v)!=2 or not all(len(x)==3 for x in handles):
    refused.append([h,i,c,a,'boundOrHandles']);continue
   pair=[(handles[0][1],handles[0][2]),(handles[1][1],handles[1][2])]
   if not all(b[l:l+3]==wide for l,r in pair):
    refused.append([h,i,c,a,'wideFrames']);continue
   C['boundedWidePair']+=1;by[c]+=1
   C['firstNonempty']+=bool(v[0]);C['secondNonempty']+=bool(v[1]);C['bothNonempty']+=bool(v[0]and v[1]);C['bothEmpty']+=not v[0]and not v[1]
   C['partBasenamePair']+=bool(v[0]and v[1]and v[0].casefold().endswith('.sldprt')and simple_name(v[0])==simple_name(v[1]))
   for l,r in pair:
    for d0 in(-4,-2,2,4):
     C['stringShiftTests']+=1
     try:q,_=string(b,l+d0)
     except BAD:continue
     shift['string'+str(d0)]+=b[l+d0:l+d0+3]==wide and q==r
   fields=[[a,start,'cmgrLiteralDocument.externalObjectClass'],[start,start+len(handle),'cmgrLiteralDocument.stringHandleClass'],[pair[0][0],pair[0][1],'cmgrLiteralDocument.firstOpaqueUnicodeCString'],[pair[1][0],pair[1][1],'cmgrLiteralDocument.secondOpaqueUnicodeCString']]
   assert fields[1][1]==fields[2][0]
   proof.append([h,i,c,len(b),sha256(b).hexdigest(),a,stop,[A,Z,ll,rr],fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,byCode=by,shifted=shift,rows=sorted(proof),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
