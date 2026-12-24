"""Check alternate first ModelHeader metadata records against a following typed pair."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import read as external
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Config-N-ModelHeader':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==53261\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"

W={}
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']:
  if(l,r)in(('headerLog.fileDefinitionString','<end>'),('headerLog.fileDefinitionString','headerStamp.modelStampsWord8CopyLE32')):
   assert(h,i)not in W;W[h,i]=(c,a,z,n)
ref=json.loads(lzma.decompress((S/'EXP1475/third-header-stamp.json.xz').read_bytes()))
R={(r[0],r[3]):r for r in ref['rows']if r[1]==p.mode and r[3]>=0 and len(r[6])==1 and not r[7]}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Config-\\d+-ModelHeader)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Config-\\d+-ModelHeader$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"


proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];mapped=collections.Counter();refused=[];by=collections.Counter();errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 for i,name,v in rr:
  m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ModelHeader',name,re.I)
  if not m:continue
  cfg=int(m[1]);b=base64.b64decode(v)
  if p.mode=='original':
   if(h,i)not in W:continue
   cc,lo,hi,n=W.pop((h,i));assert(cc,n)==(c,len(b))
  elif(h,cfg)in R:continue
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
  classes={};slot=1;handle=None;refs=0
  for su,sv,sk in spans:
   if sk=='classDeclaration':
    n=u16(b,su+4);assert b[su:su+2]==bytes([255])*2 and su+6+n==sv
    v0=b[su+6:sv];assert v0 not in classes.values()
    classes[slot]=v0
    if v0==b'moCStringHandle_c':handle=slot
    slot+=2
   elif sk=='classReference':
    types={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
    tag=u16(b,su);assert tag in types and classes[tag&0x7fff]==types[tag]
    refs+=1;slot+=1
  assert handle is not None and slot==handle+2 and u16(b,a)==(0x8000|handle)
  ext=next(j for j,k0 in classes.items()if k0==b'moExtObject_c')
  try:external(b,literal[0],c)
  except errors:pass
  else:continue
  C['refusedByExternal']+=1
  trailer=b[u:u+3];C['trailer_'+trailer.hex()]+=1
  if trailer not in (bytes.fromhex('050000'),bytes.fromhex('030001')):continue
  try:
   k=u+7;inline=[]
   for j in range(0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3):
    assert b[k:k+3]==bytes.fromhex('fffeff')
    q,s0=string(b,k);assert not s0
    inline.append([k,q]);k=q
   k+=18 if c>=14000 else 17
   assert b[k:k+3]==bytes.fromhex('fffeff')
   stop,label=string(b,k);assert stop<=hi
  except errors:
   C['alternateFirstRefused']+=1;continue
  C['alternateFirst']+=1
  candidates=[]
  for m in re.finditer(bytes.fromhex('fffeff'),b[stop:hi]):
   x=stop+m.start()
   if x<stop+4 or u16(b,x-2)!=(0x8000|handle)or u16(b,x-4)!=(0x8000|ext):continue
   try:h2,vv,sb,ii,k2,z2,lab2=external(b,x-2,c)
   except errors:continue
   if len(vv)!=2 or len(h2)!=2 or h2[0][0]!=x-2 or h2[0][1]!=x or z2>hi:continue
   if not vv[0].casefold().endswith('.sldprt')or vv[0].replace(chr(92),'/').rsplit('/',1)[-1].casefold().removesuffix('.sldprt')!=vv[1].replace(chr(92),'/').rsplit('/',1)[-1].casefold().removesuffix('.sldprt'):continue
   candidates.append([x,h2,sb,ii,k2,z2])
  C['pairCandidates']+=len(candidates)
  if len(candidates)!=1:
   C['pairRefused']+=1;refused.append([h,i,c,cfg,a,hi]);continue
  x,h2,sb,ii,k2,z2=candidates[0];y=h2[0][2];l=h2[1][1];z=h2[1][2]
  assert h2==[[x-2,x,y],[y,l,z]]and l==y+2 and u16(b,y)==(0x8000|handle)and z==sb
  assert b[z:z+3]in (bytes.fromhex('020000'),bytes.fromhex('030000'))
  assert all(b[v:v+3]==bytes.fromhex('fffeff')and string(b,v)[0]==w for v,w in [[x,y],[l,z],*ii,[k2,z2]])
  assert stop<=x-4 and z2<=hi
  C['checked']+=1;C['typedEarlierRefs']+=refs;C['firstInlineStrings']+=len(inline);C['secondInlineStrings']+=len(ii);C['firstFinalNonempty']+=bool(label);C['secondFinalNonempty']+=bool(string(b,k2)[1]);by[c]+=1
  fields=[[a,a+2,'modelHeader.localCStringHandleTagLE16'],[a+2,u,'modelHeader.opaqueUnicodeCString'],[u,u+3,'modelHeader.externalStringTrailerUnknown']]
  fields.extend([[v,w,'modelHeader.opaqueUnicodeCString']for v,w in[*inline,[k,stop]]])
  fields.extend([[x-4,x-2,'modelHeader.localExternalClassTagMatchLE16'],[x-2,x,'modelHeader.localCStringHandleTagMatchLE16'],[x,y,'modelHeader.pairedPartPathCString'],[y,l,'modelHeader.localCStringHandleTagMatchLE16'],[l,z,'modelHeader.pairedPartBasenameCString'],[z,z+3,'modelHeader.externalStringTrailerUnknown']])
  fields.extend([[v,w,'modelHeader.opaqueUnicodeCString']for v,w in[*ii,[k2,z2]]])
  assert all(a<=v<w<=hi for v,w,_ in fields)and all(f[1]<=g[0]for f,g in zip(fields,fields[1:]))
  for v,w,name0 in fields:mapped[name0]+=w-v
  for v,tag0 in [[a,0x8000|handle],[x-4,0x8000|ext],[x-2,0x8000|handle],[y,0x8000|handle]]:
   for d in (-4,-2,2,4):
    C['tagShiftTests']+=1;C['tagShiftMatches']+=u16(b,v+d)==tag0
  for v,w in [[a+2,u],*inline,[k,stop],[x,y],[l,z],*ii,[k2,z2]]:
   for d in (-4,-2,2,4):
    C['stringShiftTests']+=1;q=v+d
    if b[q:q+3]!=bytes.fromhex('fffeff'):continue
    try:r,t0=string(b,q)
    except errors:continue
    C['stringShiftMatches']+=r==w
  rows.append([h,i,c,cfg,len(b),hashlib.sha256(b).hexdigest(),a,hi,u,stop,x-4,z2,handle,ext,refs,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,mapped=mapped,byCode=by,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
