import argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import read as external, declaration,simple_name
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nsel=[q for q in raw if q[5:7]==['headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32']]\nassert len(sel)==155 and sum(q[4]-q[3]for q in sel)==11790\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"
rank=subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'])
W={(h,i):(c,a,z,n)for h,i,c,a,z,_,_,n,_ in json.loads(rank)['rows']}
ref=json.loads(lzma.decompress((S/'EXP1475/third-header-stamp.json.xz').read_bytes()))
R={r[0]:r for r in ref['rows'] if r[1]==p.mode and r[3]==-1 and len(r[6])==1 and not r[7]}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|ModelStamps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();rows=[];refused=[]
errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u32(b,q):return struct.unpack_from('<I',b,q)[0]
for line in proc.stdout:
 h,c,rr,_=json.loads(line);d={i:(n,base64.b64decode(v))for i,n,v in rr}
 C['headersRead']+=1
 ss=[b for _,(n,b) in d.items()if n.endswith('ModelStamps')]
 if len(ss)!=1 or len(ss[0])<12:
  C['modelStampsRefused']+=1;continue
 st=ss[0];v0,v1,v2=struct.unpack_from('<III',st)
 for i,(name,b)in d.items():
  if not re.fullmatch(r'(?:Contents/)?Header2',name,re.I):continue
  if p.mode=='original' and (h,i)not in W:continue
  try:a,_,_,spans=header(b,c)
  except errors:C['headerRefused']+=1;continue
  if p.mode=='original':
   cc,aa,z,n=W.pop((h,i));assert c==cc and a==aa and len(b)==n and b[z:z+4]==st[:4]
  if h not in R:C['noPriorUniqueStamp']+=1;continue
  refrow=R[h];assert refrow[2]==c and refrow[4]==a
  if not v0 or not v2:C['zeroStampRefused']+=1;continue
  pairs=[j for j in range(a,min(len(b)-15,a+500)) if u32(b,j)==v2 and u32(b,j+12)==v0]
  assert pairs==[refrow[5]]
  lo,hi,bound=refrow[6][0];assert hi+3==bound and u32(b,bound)==v0 and b[lo:lo+3]==b'\xff\xfe\xff'
  if p.mode=='original':assert z==bound
  C['priorUniqueStamp']+=1
  if lo==a+2:
   C['simpleShape']+=1;continue
  C['longShape']+=1
  if not 0x8000<=struct.unpack_from('<H',b,a)[0]<0xffff or b[a+2:a+5]!=b'\xff\xfe\xff':
   C['leadRefused']+=1;continue
  try:u,t=string(b,a+2)
  except errors:C['firstStringRefused']+=1;continue

  trailer=b[u:u+3]
  if not t or u>=lo or trailer not in(bytes.fromhex('050000'),bytes.fromhex('030001')):continue
  C['variantRows']+=1
  C['flag5']+=trailer==bytes.fromhex('050000')
  C['flag3HighByte']+=trailer==bytes.fromhex('030001')
  classes={};slot=1;handle=None;references=0
  expectedTypes={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
  for su,sv,sk in spans:
   if sk=='classDeclaration':
    n=struct.unpack_from('<H',b,su+4)[0];assert b[su:su+2]==bytes([255])*2 and su+6+n==sv
    type0=b[su+6:sv];assert type0 not in classes.values()
    classes[slot]=type0
    if type0==b'moCStringHandle_c':handle=slot
    slot+=2
   elif sk=='classReference':
    tag0=struct.unpack_from('<H',b,su)[0]
    assert tag0 in expectedTypes and classes[tag0&0x7fff]==expectedTypes[tag0]
    references+=1;slot+=1
  assert handle is not None and slot==handle+2
  expected=0x8000|handle; extIndex=next(idx for idx,kind in classes.items()if kind==b'moExtObject_c')
  assert struct.unpack_from('<H',b,a)[0]==expected and struct.unpack_from('<H',b,lo-2)[0]==expected
  C['priorTypedReferences']+=references
  C['immediateClassMatch']+=1
  C['laterSameTag']+=1
  laterEnd,later=string(b,lo);assert laterEnd==hi and later and b[hi:hi+3]==bytes.fromhex('020000')
  fields=[[a,a+2,'moCStringHandleClassReferenceLE16'],[a+2,u,'secondCStringUnknownRole'],[u,u+3,'variantTrailerUnknown']]
  off=u+7
  inline=[]
  for j in range(0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3):
   assert b.startswith(bytes.fromhex('fffeff00'),off) and string(b,off)==(off+4,'')
   inline.append([off,off+4,'firstExternalInlineEmptyCString']);off+=4
  fields.extend(inline);C['firstEmptyInline']+=len(inline)
  off+=18 if c>=14000 else 17
  assert b.startswith(bytes.fromhex('fffeff'),off)
  stop,name0=string(b,off);assert stop<lo-2
  fields.append([off,stop,'firstExternalFinalCStringUnknownRole'])
  C['firstFinalNonempty']+=bool(name0)
  candidates=[]
  for m in re.finditer(bytes.fromhex('fffeff'),b[stop:lo-2]):
   x=stop+m.start()
   try:y,ts=string(b,x)
   except errors:continue
   if y!=lo-2 or x<stop+4 or struct.unpack_from('<H',b,x-2)[0]!=expected or struct.unpack_from('<H',b,x-4)[0]!=(0x8000|extIndex):continue
   paired=bool(ts)and ts.casefold().endswith('.sldprt')and simple_name(ts)==simple_name(later)
   if paired or not ts:candidates.append([x,y,ts,paired])
  assert len(candidates)==1
  x,y,ts,paired=candidates[0]
  C['pathPairs']+=paired;C['emptyPathLikeHandle']+=not ts
  h2,vv,sb,ii,k2,z2,lab2=external(b,x-2,c)
  assert len(vv)==2 and vv==[ts,later] and h2==[[x-2,x,y],[lo-2,lo,hi]] and sb==hi
  C['secondExternalRead']+=1
  cnt=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
  start=bound+4;g=17 if c<=13000 else 18;suffix=12 if c<=16000 else 16
  assert ii==[[start+4*j,start+4*j+4]for j in range(cnt)] and all(b[l:r]==bytes.fromhex('fffeff00')for l,r in ii)
  assert k2==start+4*cnt+g and z2==refrow[5]-suffix
  C['secondExternalAndStampGapAgreement']+=1
  fields.extend([[x-4,x-2,'moExtObjectClassTagLocalMatchLE16'],[x-2,x,'moCStringHandleClassTagLocalMatchLE16'],[x,y,'pairedPartPathCString'if paired else 'emptyPathLikeCStringUnknownRole'],[lo-2,lo,'moCStringHandleClassTagLocalMatchLE16'],[lo,hi,'pairedPartBasenameCString'if paired else 'laterCStringUnknownRole'],[hi,bound,'lastStringTrailerUnknown']])
  for x0,y0,k0 in fields:
   C['mappedBytes']+=y0-x0;C['rangeCount']+=1
  for x0,y0 in [[a+2,u],*[[l,r]for l,r,k0 in inline],[off,stop],[x,y],[lo,hi]]:
   for d0 in(-4,-2,2,4):
    C['stringShiftTests']+=1
    j0=x0+d0
    if b[j0:j0+3]!=bytes.fromhex('fffeff'):continue
    try:y1,txt=string(b,j0)
    except errors:continue
    C['stringShiftMatches']+=y1==y0
  rows.append([h,c,i,a,bound,fields,paired,ii,k2,z2])
assert proc.wait()==0 and (p.mode!='original' or not W)
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
