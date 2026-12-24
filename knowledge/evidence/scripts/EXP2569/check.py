import argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import read as external
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nsel=[q for q in raw if q[5:7]==['headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32']]\nassert len(sel)==155 and sum(q[4]-q[3]for q in sel)==11790\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"
W=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180)):
  if (l,r) in [('headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32'),('headerLog.fileDefinitionString','headerLog.secondCountedCStringUnknownRole'),('headerLog.secondCountedCStringUnknownRole','headerStamp.prePairModelStampsWord0CopyLE32')]:W[h,i].append([c,a,z,l,r,n])
ref=json.loads(lzma.decompress((S/'EXP1475/third-header-stamp.json.xz').read_bytes()))
R={r[0]:r for r in ref['rows'] if r[1]==p.mode and r[3]==-1 and len(r[6])==1 and not r[7]}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|ModelStamps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)

C=collections.Counter(shiftMatches=0,priorWrongClass=0,refShiftMatches=0,wrongSlotMatches=0);by=collections.Counter();rows=[];refused=[];X=collections.Counter(stringShiftMatches=0);gaps=[];objects=[]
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
  bounds=W.pop((h,i),[])
  if p.mode=='original':assert len(bounds)in(1,2)and all(q[0]==c and q[-1]==len(b)for q in bounds)
  if h not in R:C['noPriorUniqueStamp']+=1;continue
  refrow=R[h];assert refrow[2]==c and refrow[4]==a
  if not v0 or not v2:C['zeroStampRefused']+=1;continue
  pairs=[j for j in range(a,min(len(b)-15,a+500)) if u32(b,j)==v2 and u32(b,j+12)==v0]
  assert pairs==[refrow[5]]
  lo,hi,bound=refrow[6][0];assert hi+3==bound and u32(b,bound)==v0 and b[lo:lo+3]==b'\xff\xfe\xff'
  C['priorUniqueStamp']+=1
  if lo!=a+2 or not 0x8000<=struct.unpack_from('<H',b,a)[0]<0xffff:
   C['leadRefused']+=1;refused.append([h,c,i,a,bound,'lead']);continue
  e,t=string(b,lo)
  if e!=hi or not t:C['stringRefused']+=1;continue
  if b[e:e+3]not in(b'\x02\0\0',b'\x03\0\0'):C['trailerRefused']+=1;continue
  if p.mode=='original':
   if len(bounds)==1:assert bounds[0][1:3]==[a,bound]
   else:assert [(q[1],q[2])for q in bounds]==[(a,lo),(hi,bound)]
   C['scope'+str(len(bounds))]+=1
  
  assert b[e:e+3]==b'\x02\0\0'
  C['framed']+=1;by[c]+=1
  for d0 in(-4,-2,2,4):
   C['shiftTests']+=1
   k=lo+d0
   if k<a or b[k:k+3]!=b'\xff\xfe\xff':continue
   try:y,s=string(b,k)
   except errors:continue
   C['shiftMatches']+=bool(s)and y+3==bound and b[y:y+3]==b'\x02\0\0'
  
  classes={};slot=1;handle=None;references=0
  expectedTypes={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
  for u,v,k in spans:
   if k=='classDeclaration':
    n=struct.unpack_from('<H',b,u+4)[0]
    assert b[u:u+2]==bytes([255])*2 and u+6+n==v
    label=b[u+6:v]
    assert label not in [q[0]for q in classes.values()]
    classes[slot]=(label,u,v)
    if label==b'moCStringHandle_c':
     assert handle is None
     handle=slot
    slot+=2;C['literalDeclarations']+=1
   elif k=='classReference':
    tag=struct.unpack_from('<H',b,u)[0]
    assert tag in expectedTypes and tag&0x7fff in classes
    actual=classes[tag&0x7fff][0]
    C['priorWrongClass']+=actual!=expectedTypes[tag]
    assert actual==expectedTypes[tag]
    references+=1;slot+=1
  assert handle is not None and slot==handle+2
  C['priorTypedReferences']+=references
  target=struct.unpack_from('<H',b,a)[0]
  expected=0x8000|handle
  assert target==expected
  assert classes[handle][2]==next(x[0]for x in spans if x[2]=='fileDefinitionString')
  C['leadClassMatch']+=1
  C['refShiftTests']+=6
  C['refShiftMatches']+=sum(struct.unpack_from('<H',b,a+d)[0]==expected for d in(-4,-2,-1,1,2,4))
  C['wrongSlotTests']+=4
  C['wrongSlotMatches']+=sum(target==(0x8000|(handle+d))for d in(-2,-1,1,2))

  try:h2,vv,sb,ii,k2,z2,lab2=external(b,classes[handle][1],c)
  except errors:
   X['externalRefused']+=1;gaps.append([h,c,i,a,bound,'externalRead']);continue
  if len(vv)!=2 or h2[1]!=[a,lo,hi] or sb!=hi or sb+3!=bound:
   X['externalBoundRefused']+=1;gaps.append([h,c,i,a,bound,'bound']);continue
  X['externalRead']+=1
  cnt=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
  gap=17 if c<=13000 else 18
  suffix=12 if c<=16000 else 16
  start=bound+4
  X['finalNonempty']+=bool(lab2)
  if ii!=[[start+4*j,start+4*j+4]for j in range(cnt)]or not all(b[l:r]==bytes.fromhex('fffeff00')for l,r in ii):
   X['inlineMismatch']+=1;gaps.append([h,c,i,a,bound,'inline',ii]);continue
  if k2!=start+4*cnt+gap or z2!=refrow[5]-suffix:
   X['gapEndMismatch']+=1;gaps.append([h,c,i,a,bound,'end',z2,refrow[5]]);continue

  X['exactBoundary']+=1;X['inlineStrings']+=len(ii)
  X['nonemptyFinalInAgreement']+=bool(lab2)
  assert struct.unpack_from('<I',b,sb+3)[0]==v0
  for l,r in [*ii,[k2,z2]]:
   for shift in (-4,-2,2,4):
    X['stringShiftTests']+=1;k0=l+shift
    if b[k0:k0+3]!=bytes.fromhex('fffeff'):continue
    try:r0,txt=string(b,k0)
    except errors:continue
    X['stringShiftMatches']+=r0==r
  objects.append([h,c,i,a,lo,hi,bound,ii,k2,z2,refrow[5],handle,list(classes[handle][1:])])



assert proc.wait()==0 and not W
assert X['exactBoundary']==(166 if p.mode=='original' else 748)
print(json.dumps(dict(counts=X,rows=sorted(objects),refused=sorted(gaps)),sort_keys=True,separators=(',',':')))
