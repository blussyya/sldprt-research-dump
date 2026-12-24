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
C=collections.Counter();by=collections.Counter();rows=[];controls=[];D=collections.Counter(priorWrongClass=0,shiftRefMatches=0,wrongIndexMatches=0,pathShiftMatches=0,pathTagShiftMatches=0);bad=[];bounded=[];tagShifted=[];X=collections.Counter(extClassShiftMatches=0,stringShiftMatches=0);objects=[];gapMismatch=[]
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
  if not t or u>=lo or b[u:u+3] not in(b'\x02\0\0',b'\x03\0\0'):
   C['firstStringRefused']+=1;continue
  literal=[(x,y)for x,y,k in spans if k=='classDeclaration' and b[x:y]==declaration('moCStringHandle_c')]
  assert len(literal)==1
  try:handles,values,body,inline,k,stop,label=external(b,literal[0][0],c)
  except errors:C['externalReadRefused']+=1;continue
  if len(values)!=2 or handles[1]!=[a,a+2,u] or body!=u or not u<k<stop<lo-2:
   C['externalBoundsRefused']+=1;continue
  if b[lo-2:lo]!=b[a:a+2] or string(b,lo)[0]!=hi or b[hi:hi+3]!=b'\x02\0\0':
   C['repeatedTagRefused']+=1;continue
  # Each counted Unicode field remains a separately bounded string. No field role is assumed.
  if not all(b[x:x+3]==b'\xff\xfe\xff'and string(b,x)[0]==y and u<x<y<=stop for x,y in [*inline,[k,stop]]):
   C['inlineRefused']+=1;continue
  classes={};slot=1;handle=None;references=0
  expectedTypes={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
  for su,sv,sk in spans:
   if sk=='classDeclaration':
    n=struct.unpack_from('<H',b,su+4)[0]
    assert b[su:su+2]==bytes([255])*2 and su+6+n==sv
    type0=b[su+6:sv]
    assert type0 not in [q[0]for q in classes.values()]
    classes[slot]=(type0,su,sv)
    if type0==b'moCStringHandle_c':
     assert handle is None
     handle=slot
    slot+=2;D['literalDeclarations']+=1
   elif sk=='classReference':
    tag=struct.unpack_from('<H',b,su)[0]
    assert tag in expectedTypes and tag&0x7fff in classes
    actual=classes[tag&0x7fff][0]
    D['priorWrongClass']+=actual!=expectedTypes[tag]
    assert actual==expectedTypes[tag]
    references+=1;slot+=1
  assert handle is not None and slot==handle+2
  C['priorTypedReferences']+=references

  assert handle is not None and slot==handle+2
  target=struct.unpack_from('<H',b,a)[0]
  D['priorTypedReferences']+=references
  D['immediateClassMatch']+=target==(0x8000|handle)
  D['laterSameTag']+=struct.unpack_from('<H',b,lo-2)[0]==target
  assert target==(0x8000|handle)
  for at in (a,lo-2):
   D['shiftRefTests']+=6
   D['shiftRefMatches']+=sum(struct.unpack_from('<H',b,at+d)[0]==target for d in(-4,-2,-1,1,2,4))
  D['wrongIndexTests']+=4
  D['wrongIndexMatches']+=sum(target==(0x8000|(handle+d))for d in(-2,-1,1,2))
  D['interveningGapMin']=min(D.get('interveningGapMin',1<<31),lo-2-stop)
  D['interveningGapMax']=max(D['interveningGapMax'],lo-2-stop)
  D['firstHandlePartSuffix']+=values[0].casefold().endswith('.sldprt')
  D['immediateNormalizedBasename']+=simple_name(values[0])==simple_name(values[1])
  D['immediateExactBasename']+=values[0].replace('\\','/').rsplit('/',1)[-1]==values[1]
  later=string(b,lo)[1]
  D['laterEqualsFirstHandle']+=later==values[0]
  D['laterEqualsSecondHandle']+=later==values[1]
  D['laterNormalizedBasename']+=simple_name(later)==simple_name(values[0])
  D['laterEqualsFinalString']+=later==label

  candidates=[]
  for m in re.finditer(bytes.fromhex('fffeff'),b[stop:lo-2]):
   x=stop+m.start()
   try:y,ts=string(b,x)
   except errors:continue
   if y!=lo-2 or not ts or not ts.isprintable() or not ts.casefold().endswith('.sldprt'):continue
   if x<stop+2 or b[x-2:x]!=b[a:a+2]:continue
   if simple_name(ts)!=simple_name(later) or not later:continue
   candidates.append((x,y,ts))
  if len(candidates)==1:
   x,y,ts=candidates[0]
   extIndex=next(idx for idx,info in classes.items()if info[0]==b'moExtObject_c')
   extTag=struct.unpack_from('<H',b,x-4)[0]
   assert extTag==(0x8000|extIndex)
   X['extClassMatch']+=1;X['extClassShiftTests']+=6
   X['extClassShiftMatches']+=sum(struct.unpack_from('<H',b,x-4+d)[0]==(0x8000|extIndex)for d in(-4,-2,-1,1,2,4))
   h2,vv,sb,ii,k2,z2,lab2=external(b,x-2,c)
   assert len(vv)==2 and vv[0]==ts and vv[1]==later and h2==[[x-2,x,y],[lo-2,lo,hi]] and sb==hi
   assert b[sb:sb+3]==b'\x02\0\0' and sb+3==bound
   assert struct.unpack_from('<I',b,sb+3)[0]==v0
   cnt=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
   gap=17 if c<=13000 else 18
   suffix=12 if c<=16000 else 16
   start=bound+4

   X['externalReadPathName']+=1
   if ii!=[[start+4*j,start+4*j+4]for j in range(cnt)] or not all(b[l:r]==bytes.fromhex('fffeff00')for l,r in ii) or k2!=start+4*cnt+gap or z2!=refrow[5]-suffix or string(b,k2)[0]!=z2:
    X['externalAndStampGapMismatch']+=1
    gapMismatch.append([h,c,i,x,lo,ii,k2,z2,refrow[5]])
    continue
   X['externalAndStampGapAgreement']+=1;X['inlineStrings']+=len(ii);X['finalNonempty']+=bool(lab2)
   for l,r in [*ii,[k2,z2]]:
    for d0 in(-4,-2,2,4):
     X['stringShiftTests']+=1
     k0=l+d0
     if b[k0:k0+3]!=bytes.fromhex('fffeff'):continue
     try:r0,val=string(b,k0)
     except errors:continue
     X['stringShiftMatches']+=r0==r
   objects.append([h,c,i,a,bound,x,y,lo,hi,start,ii,k2,z2,refrow[5],extIndex,handle,list(classes[extIndex][1:]),[[x-4,x-2,'moExtObjectClassTagLocalMatchLE16']]])

   D['pathNamePair']+=1;D['pathBytes']+=y-x
   D['pathEqualsFirst']+=ts==values[0]
   D['pathEqualsImmediate']+=ts==values[1]
   D['pathEqualsLater']+=ts==later
   D['pathNormalizedFirst']+=simple_name(ts)==simple_name(values[0])
   D['pathNormalizedImmediate']+=simple_name(ts)==simple_name(values[1])
   D['pathOffsetMin']=min(D.get('pathOffsetMin',1<<31),x-stop)
   D['pathOffsetMax']=max(D['pathOffsetMax'],x-stop)
   for d0 in(-4,-2,2,4):
    D['pathShiftTests']+=1
    j0=x+d0
    if j0<stop or b[j0:j0+3]!=bytes.fromhex('fffeff'):continue
    try:y0,ts0=string(b,j0)
    except errors:continue
    D['pathShiftMatches']+=y0==y and bool(ts0)and ts0.casefold().endswith('.sldprt')and simple_name(ts0)==simple_name(later)
   for d0 in(-4,-2,-1,1,2,4):
    D['pathTagShiftTests']+=1
    if b[x-2+d0:x+d0]==b[a:a+2]:
     D['pathTagShiftMatches']+=1
     tagShifted.append([h,c,i,x-2,d0])
   bounded.append([h,c,i,a,bound,stop,x,y,lo,hi,[[x-2,x,'copiedCStringHandleClassTagBits'],[x,y,'pairedPartPathCString']]])
  else:
   bad.append([h,c,i,a,bound,stop,lo,hi,len(candidates)])
   D['pathNamePairRefused']+=1
  C['externalRead']+=1
  C['inlineStrings']+=len(inline)
  C['emptyInlineStrings']+=sum(not string(b,x)[1]for x,y in inline)
  C['emptyFinalExternalString']+=not label
  for x,y in [[a+2,u],*inline,[k,stop],[lo,hi]]:
   C['countedBytes']+=y-x
   for delta in(-4,-2,2,4):
    j=x+delta
    if j<0 or b[j:j+3]!=b'\xff\xfe\xff':continue
    try:q,v=string(b,j)
    except errors:continue
    if q==y:controls.append([h,i,x,j,y])
  by[c]+=1
  fields=[[a,a+2,'moCStringHandleClassReferenceLE16'],[u,u+3,'firstStringTrailerUnknown'],[lo-2,lo,'copiedCStringHandleClassTagBits'],[hi,bound,'lastStringTrailerUnknown']]
  rows.append([h,c,i,a,bound,u,lo,hi,handle,list(classes[handle][1:]),fields,b[u]])
  continue
assert proc.wait()==0 and (p.mode!='original' or not W)
assert X['externalReadPathName']==(22 if p.mode=='original'else 182) and X['externalReadPathName']==X['externalAndStampGapAgreement']+X['externalAndStampGapMismatch']
print(json.dumps(dict(counts=X,rows=sorted(objects),gapMismatch=sorted(gapMismatch),pathRefused=sorted(bad)),sort_keys=True,separators=(',',':')))
