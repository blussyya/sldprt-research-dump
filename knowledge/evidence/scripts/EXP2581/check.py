"""Bound longer external-shaped string records in numbered ModelHeader metadata."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import read as external,declaration,simple_name
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Config-N-ModelHeader':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==53261\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
W=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']:
  if(l,r)in(('headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32'),('headerLog.fileDefinitionString','headerLog.secondCountedCStringUnknownRole'),('headerLog.secondCountedCStringUnknownRole','headerStamp.prePairModelStampsWord0CopyLE32')):W[h,i].append([c,a,z,l,r,n])
ref=json.loads(lzma.decompress((S/'EXP1475/third-header-stamp.json.xz').read_bytes()))
R={(r[0],r[3]):r for r in ref['rows']if r[1]==p.mode and r[3]>=0 and len(r[6])==1 and not r[7]}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Config-\\d+-ModelHeader)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Config-\\d+-ModelHeader$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"

proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];mapped=collections.Counter();by=collections.Counter()
errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 for i,name,v in rr:
  m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ModelHeader',name,re.I)
  if not m:continue
  if p.mode=='original'and(h,i)not in W:continue
  b=base64.b64decode(v);cfg=int(m[1]);C['read']+=1
  bounds=W.pop((h,i),[])
  if p.mode=='original':assert all(r[0]==c and r[-1]==len(b)for r in bounds)
  row=R.get((h,cfg))
  if row is None:
   C['noPinnedBoundary']+=1;continue
  try:a,_,_,spans=header(b,c)
  except errors:
   C['headerRefused']+=1;continue
  assert row[2]==c and row[4]==a
  lo,hi,bound=row[6][0]
  if p.mode=='original':
   if len(bounds)==1:assert bounds[0][1:3]==[a,bound]
   else:assert [(r[1],r[2])for r in bounds]==[(a,lo),(hi,bound)]
  if lo==a+2:
   C['simpleSkipped']+=1;continue
  C['longShape']+=1
  if len(bounds)>1 or hi+3!=bound or b[hi:bound]!=bytes.fromhex('020000')or b[a+2:a+5]!=bytes.fromhex('fffeff'):
   C['boundaryRefused']+=1;continue
  try:u,t=string(b,a+2);v,later=string(b,lo)
  except errors:C['leadStringRefused']+=1;continue
  if not t or not later or u>=lo or v!=hi:
   C['leadStringRefused']+=1;continue
  classes={};slot=1;handle=None;refs=0
  expectedTypes={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
  for su,sv,sk in spans:
   if sk=='classDeclaration':
    n=u16(b,su+4)
    assert b[su:su+2]==bytes([255])*2 and su+6+n==sv
    type0=b[su+6:sv];assert type0 not in [q[0]for q in classes.values()]
    classes[slot]=(type0,su,sv)
    if type0==b'moCStringHandle_c':handle=slot
    slot+=2
   elif sk=='classReference':
    tag0=u16(b,su)
    assert tag0 in expectedTypes and classes[tag0&0x7fff][0]==expectedTypes[tag0]
    refs+=1;slot+=1
  assert handle is not None and slot==handle+2
  target=0x8000|handle
  extIndex=next(idx for idx,k in classes.items()if k[0]==b'moExtObject_c')
  if u16(b,a)!=target or u16(b,lo-2)!=target:
   C['localTagRefused']+=1;continue
  trailer=b[u:u+3]
  inline=[];form=None
  try:
   if trailer in (bytes.fromhex('020000'),bytes.fromhex('030000')):
    handles,values,body,ii,k,stop,label=external(b,classes[handle][1],c)
    if len(values)!=2 or handles[1]!=[a,a+2,u]or body!=u or not u<k<stop<lo-2:raise ValueError('externalFirst')
    assert values[1]==t
    inline=ii;form='ordinary'
   elif trailer in(bytes.fromhex('050000'),bytes.fromhex('030001')):
    k=u+7
    for j in range(0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3):
     if b[k:k+4]!=bytes.fromhex('fffeff00')or string(b,k)!=(k+4,''):raise ValueError('alternateInline')
     inline.append([k,k+4]);k+=4
    k+=18 if c>=14000 else 17
    if b[k:k+3]!=bytes.fromhex('fffeff'):raise ValueError('alternateString')
    stop,label=string(b,k)
    if not k<stop<lo-2:raise ValueError('alternateEnd')
    form='alternate'
   else:raise ValueError('trailer')
   for x,y in [*inline,[k,stop]]:
    if b[x:x+3]!=bytes.fromhex('fffeff')or string(b,x)[0]!=y or not u<x<y<=stop:raise ValueError('inline')
  except errors:
   C['firstExternalRefused']+=1;continue
  candidates=[]
  for m in re.finditer(bytes.fromhex('fffeff'),b[stop:lo-2]):
   x=stop+m.start()
   try:y,ts=string(b,x)
   except errors:continue
   if y!=lo-2 or x<stop+4 or u16(b,x-2)!=target or u16(b,x-4)!=(0x8000|extIndex):continue
   paired=bool(ts)and ts.casefold().endswith('.sldprt')and simple_name(ts)==simple_name(later)
   if paired or not ts:candidates.append([x,y,ts,paired])
  if len(candidates)!=1:
   C['secondHandlePairRefused']+=1;continue
  x,y,ts,paired=candidates[0]
  try:h2,vv,sb,ii,k2,z2,lab2=external(b,x-2,c)
  except errors:
   C['secondExternalRefused']+=1;continue
  if vv!=[ts,later]or h2!=[[x-2,x,y],[lo-2,lo,hi]]or sb!=hi:
   C['secondExternalRefused']+=1;continue
  C['accepted']+=1;C[form]+=1;C['typedEarlierRefs']+=refs;C['pathPair']+=paired;C['emptyPathLike']+=not ts;C['inlineStrings']+=len(inline);by[c]+=1
  fields=[[a,a+2,'modelHeader.localCStringHandleTagLE16'],[a+2,u,'modelHeader.opaqueUnicodeCString'],[u,u+3,'modelHeader.externalStringTrailerUnknown']]
  fields.extend([[x0,y0,'modelHeader.opaqueUnicodeCString']for x0,y0 in [*inline,[k,stop]]])
  fields.extend([[x-4,x-2,'modelHeader.localExternalClassTagMatchLE16'],[x-2,x,'modelHeader.localCStringHandleTagMatchLE16'],[x,y,'modelHeader.pairedPartPathCString'if paired else 'modelHeader.opaqueUnicodeCString'],[lo-2,lo,'modelHeader.localCStringHandleTagMatchLE16'],[lo,hi,'modelHeader.pairedPartBasenameCString'if paired else 'modelHeader.opaqueUnicodeCString'],[hi,bound,'modelHeader.externalStringTrailerUnknown']])
  for x0,y0,k0 in fields:
   assert a<=x0<y0<=bound
   mapped[k0]+=y0-x0
  assert all(a0[1]<=b0[0]for a0,b0 in zip(fields,fields[1:]))
  for x0,y0 in [[a+2,u],*inline,[k,stop],[x,y],[lo,hi]]:
   for d in(-4,-2,2,4):
    C['stringShiftTests']+=1
    q=x0+d
    if b[q:q+3]!=bytes.fromhex('fffeff'):continue
    try:r,s0=string(b,q)
    except errors:continue
    C['stringShiftMatches']+=r==y0
  rows.append([h,i,c,cfg,len(b),hashlib.sha256(b).hexdigest(),a,lo,hi,bound,handle,refs,form,paired,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,mapped=mapped,byCode=by,rows=sorted(rows),refused=refused),sort_keys=True,separators=(',',':')))
