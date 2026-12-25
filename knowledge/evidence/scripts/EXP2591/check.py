"""Check a first external-shaped Header2 metadata record outside stamp-pair scope."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','lateProof','modelProof'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import read as external
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"

if p.lateProof==p.modelProof=='-':lateRaw,modelRaw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:lateRaw,modelRaw=[Path(x).read_bytes()for x in (p.lateProof,p.modelProof)]
assert hashlib.sha256(modelRaw).hexdigest()=={'original':'708bcf0572efcf52d6243c5472943d42caf5d4b24e3664005efe4b8ac81ab849','net':'34dbc95e08934710fd93e53504aad441e33b96bb7a2cf6e8faa2cf2737a63a74'}[p.mode]
numbered=json.loads(lzma.decompress(modelRaw))['rows']
assert hashlib.sha256(lateRaw).hexdigest()=={'original':'320ed2a2e7525dc9ede771ad66eac7ef3c18a341d1e7233661a98d8579440efa','net':'eddba20664882f56a2fb6be0985977715def03039e56d4c17446b4473f378e19'}[p.mode]
late={(r[0],r[1])for r in json.loads(lzma.decompress(lateRaw))['rows']if r[7]}
W={}
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']:
  if(l,r)in(('headerLog.fileDefinitionString','<end>'),('headerLog.fileDefinitionString','headerStamp.modelStampsWord8CopyLE32')) and (h,i) not in late:
   assert(h,i)not in W;W[h,i]=(c,a,z,n)
ref=json.loads(lzma.decompress((S/'EXP1475/third-header-stamp.json.xz').read_bytes()))
R={(r[0],r[3]):r for r in ref['rows']if r[1]==p.mode and r[3]<0 and len(r[6])==1 and not r[7]}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"


proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];mapped=collections.Counter();refused=[];by=collections.Counter();errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 for i,name,v in rr:
  m=re.fullmatch(r'(?:Contents/)?Header2',name,re.I)
  if not m:continue
  cfg=-1;b=base64.b64decode(v)
  if p.mode=='original':
   if(h,i)not in W:continue
   cc,lo,hi,n=W.pop((h,i));assert(cc,n)==(c,len(b))
  elif(h,cfg)in R or(h,i)in late:continue
  else:lo=None;hi=len(b)
  C['read']+=1
  try:a,_,_,spans=header(b,c)
  except errors:C['headerRefused']+=1;continue
  if lo is not None:assert a==lo
  # Only metadata framing is examined; no current model stamp or body stream is read.
  if a+6>hi or not 0x8000<=u16(b,a)<0xffff or b[a+2:a+5]!=bytes.fromhex('fffeff'):
   C['leadRefused']+=1;continue
  try:u,t=string(b,a+2)
  except errors:C['stringRefused']+=1;continue
  if not t or u+3>hi:C['stringRefused']+=1;continue
  C['stringCandidate']+=1
  literal=[l for l,r,k in spans if k=='classDeclaration'and b[l+6:r]==b'moCStringHandle_c']
  assert len(literal)==1
  try:handles,values,body,inline,k,stop,label=external(b,literal[0],c)
  except errors:C['externalRefused']+=1;refused.append([h,i,c,cfg,'externalReader']);continue
  if len(values)!=2 or handles[1]!=[a,a+2,u]or body!=u or stop>hi or not u<k<stop:
   C['externalBoundsRefused']+=1;continue
  if not all(b[x:x+3]==bytes.fromhex('fffeff')and string(b,x)[0]==y and u<x<y<=stop for x,y in[*inline,[k,stop]]):
   C['inlineRefused']+=1;continue
  classes={};slot=1;handle=None;refs=0
  types={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
  for su,sv,sk in spans:
   if sk=='classDeclaration':
    n=u16(b,su+4);assert b[su:su+2]==bytes([255])*2 and su+6+n==sv
    v0=b[su+6:sv];assert v0 not in classes.values()
    classes[slot]=v0
    if v0==b'moCStringHandle_c':handle=slot
    slot+=2
   elif sk=='classReference':
    tag=u16(b,su);assert tag in types and classes[tag&0x7fff]==types[tag]
    refs+=1;slot+=1
  assert handle is not None and slot==handle+2 and u16(b,a)==(0x8000|handle)
  C['checkedFirstExternal']+=1;C['typedPriorReferences']+=refs
  C['inlineStrings']+=len(inline);C['nonemptyInline']+=sum(bool(string(b,x)[1])for x,y in inline)
  C['finalNonempty']+=bool(label);by[c]+=1
  fields=[[a,a+2,'headerLog.localCStringHandleTagLE16'],[a+2,u,'headerLog.opaqueUnicodeCString'],[u,u+3,'headerLog.externalStringTrailerUnknown']]
  fields.extend([[x,y,'headerLog.opaqueUnicodeCString']for x,y in[*inline,[k,stop]]])
  for x,y,k0 in fields:
   assert a<=x<y<=hi
   mapped[k0]+=y-x
  for d in(-4,-2,2,4):
   C['tagShiftTests']+=1;C['tagShiftMatches']+=u16(b,a+d)==(0x8000|handle)
  for x,y in[[a+2,u],*inline,[k,stop]]:
   for d in(-4,-2,2,4):
    C['stringShiftTests']+=1
    q=x+d
    if b[q:q+3]!=bytes.fromhex('fffeff'):continue
    try:r,t0=string(b,q)
    except errors:continue
    C['stringShiftMatches']+=r==y
  rows.append([h,i,c,cfg,len(b),hashlib.sha256(b).hexdigest(),a,hi,u,stop,handle,refs,fields])
assert proc.wait()==0 and not W
joined=[]
for x in rows:
 for y in numbered:
  if x[0]!=y[0]:continue
  same=x[4:6]==y[4:6];bounds=x[6:12]==y[6:12];fields=[r[:2]for r in x[-1]]==[r[:2]for r in y[-1]]
  C['sameFileNumberedCandidate']+=1;C['wholeStreamDigestEqual']+=same;C['boundAndFieldExtentsEqual']+=bounds and fields
  joined.append([x[0],x[1],y[1],same,bounds,fields])
print(json.dumps(dict(counts=C,mapped=mapped,byCode=by,rows=sorted(rows),refused=sorted(refused),numberedJoin=sorted(joined)),sort_keys=True,separators=(',',':')))
