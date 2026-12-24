import datetime,xml.etree.ElementTree as ET,argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string,headers
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import read as external,declaration
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nsel=[q for q in raw if q[5:7]==['headerLog.fileDefinitionString','<end>']]\nassert len(sel)==14 and sum(q[4]-q[3]for q in sel)==9414\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"
rank=subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'])
W={(h,i):(c,a,z,n)for h,i,c,a,z,_,_,n,_ in json.loads(rank)['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|ModelStamps|CMgrHdr2)|docProps\\/core\\.xml|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];shifted=[];by=collections.Counter();errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u32(b,q):return struct.unpack_from('<I',b,q)[0]
for line in proc.stdout:
 h,c,rr,H=json.loads(line);d={i:(n,base64.b64decode(v))for i,n,v in rr}
 ss=[b for _,(n,b)in d.items()if n.endswith('ModelStamps')]
 if len(ss)!=1 or len(ss[0])<12:C['noStamps']+=1;v0=v1=v2=0
 else:st=ss[0];v0,v1,v2=struct.unpack_from('<III',st)
 conf=[b for _,(n,b)in d.items()if n.endswith('CMgrHdr2')]
 try:configs=headers(conf[0],c)[0]if len(conf)==1 else []
 except errors:configs=[]
 act=[r for r in configs if r[3]==1]
 for i,(name,b)in d.items():
  if not re.fullmatch(r'(?:Contents/)?Header2',name,re.I):continue
  if p.mode=='original' and (h,i)not in W:continue
  try:end,_,logs,spans=header(b,c)
  except errors:C['headerRefused']+=1;continue
  if p.mode=='original':
   cc,a,z,n=W.pop((h,i));assert(cc,a,z,n)==(c,end,len(b),len(b))
  else:a=end;z=len(b)
  hits=[j for j in range(a,z-15)if u32(b,j)==v2 and u32(b,j+12)==v0] if v0 and v2 else []
  if p.mode=='net' and hits and len(hits)==1 and hits[0]-a<500:continue
  C['checked']+=1
  if len(hits)!=1 or hits[0]-a<500:
   C['pairRefused']+=1;rows.append([h,i,c,a,z,len(b),None,[],None]);continue
  k=hits[0];C['pair']+=1
  fields=[[k,k+4,'headerStamp.modelStampsWord8CopyLE32',['ModelStamps',8]],[k+12,k+16,'headerStamp.modelStampsWord0CopyLE32',['ModelStamps',0]]]
  for dx in(-4,-2,2,4):
   if a<=k+dx and k+dx+16<=z and u32(b,k+dx)==v2 and u32(b,k+dx+12)==v0:shifted.append([h,i,k,dx,'pair'])
  before=[];alt=[]
  for j in range(a,k):
   if b[j:j+3]!=bytes.fromhex('fffeff'):continue
   try:q,t=string(b,j)
   except errors:continue
   if q+7<=k and u32(b,q+3)==v0:before.append((j,q,q+3))
   for dx in(-4,-2,2,4):
    if a<=q+3+dx and q+7+dx<=k and u32(b,q+3+dx)==v0:alt.append((j,dx))
  C['earlierUnique']+=len(before)==1 and not alt
  C['shiftedPrePair']+=len(alt)
  dates={int(datetime.datetime.fromisoformat(t0.replace('Z','+00:00')).timestamp())for v,t0,created,d0 in H if t0}
  clocks={r[4]for lw,name,stamps in logs for r in stamps}
  times={}
  doc=[b0 for _,(n,b0)in d.items()if n=='docProps/core.xml']
  if len(doc)==1:
   assert bytes.fromhex('3c21444f4354595045')not in doc[0]
   try:root=ET.fromstring(doc[0])
   except ET.ParseError:root=None
   if root is not None:
    for elem in root.iter():
     role=elem.tag.rsplit('}',1)[-1]
     if role not in('created','modified')or not elem.text:continue
     try:tstamp=int(datetime.datetime.fromisoformat(elem.text.replace('Z','+00:00')).timestamp())
     except ValueError:continue
     times.setdefault(role,set()).add(tstamp)
  source={'history':dates,'log':clocks,'xmlModified':times.get('modified',set()),'xmlCreated':times.get('created',set())}
  def clock_field(at,lab,refs):
   x=u32(b,at);ok=sorted(t for t,vs in refs.items()if x and x in vs)
   if ok:
    fields.append([at,at+4,lab,ok])
    C[lab]+=1
    for dx in(-4,-2,2,4):
     if a<=at+dx and at+dx+4<=z and u32(b,at+dx)==x:shifted.append([h,i,at,dx,'clock'])
  def counted(x,y,lab,detail):
   assert b[x:x+3]==bytes.fromhex('fffeff')and string(b,x)[0]==y
   fields.append([x,y,lab,detail])
   for dx in(-4,-2,2,4):
    j=x+dx
    if j<a or b[j:j+3]!=bytes.fromhex('fffeff'):continue
    try:q,t=string(b,j)
    except errors:continue
    if q==y:shifted.append([h,i,x,dx,'string'])
  if len(before)==1 and not alt:
   lo,hi,f=before[0]
   fields.append([f,f+4,'headerStamp.prePairModelStampsWord0CopyLE32',['ModelStamps',0]])
   if 0x8000<=struct.unpack_from('<H',b,lo-2)[0]<65535 and b[hi:hi+3]in(b'\x02\0\0',b'\x03\0\0'):
    C['earlierString']+=1;counted(lo,hi,'headerLog.prePairCountedUnicodeCStringUnknownRole',['stampBound'])
    L=[(x,y)for x,y,k0 in spans if k0=='classDeclaration'and b[x:y]==declaration('moCStringHandle_c')]
    if len(L)==1 and b[a+2:a+5]==bytes.fromhex('fffeff')and b[a:a+2]==b[lo-2:lo]:
     try:handles,values,body,inline,lab,stop,_=external(b,L[0][0],c)
     except errors:pass
     else:
      if len(values)==2 and handles[1][0:2]==[a,a+2] and handles[1][2]==body and body<lab<stop<lo-2:
       C['externalFirstRead']+=1;C['externalInlineStrings']+=len(inline)
       counted(a+2,body,'headerLog.secondCountedUnicodeCStringUnknownRole',['externalShape'])
       for x,y in inline:counted(x,y,'headerLog.externalShapeInlineCStringUnknownRole',['externalShape'])
       counted(lab,stop,'headerLog.externalShapeFinalCStringUnknownRole',['externalShape'])
   start=f+4;cnt=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
   if all(b[start+4*j:start+4*j+4]==bytes.fromhex('fffeff00')for j in range(cnt)):
    t=start+4*cnt+(17 if c<=13000 else 18)
    if b[t:t+3]==bytes.fromhex('fffeff'):
     q,s=string(b,t)
     if q==k-(12 if c<=16000 else 16):
      C['nameFence']+=1;C['prefixStrings']+=cnt
      for p0 in range(cnt):counted(start+4*p0,start+4*p0+4,'headerStampGap.emptyCString',['prefix'])
      same=[r for r in configs if s and r[6]==s]
      activeName=bool(s)and len(act)==1 and s==act[0][6]
      C['activeName']+=activeName;C['emptyName']+=not s
      counted(t,q,'headerStampGap.emptyCString'if not s else 'headerStampGap.activeConfigNameCopyCString'if activeName else 'headerStampGap.countedCStringUnknownRole',['nameFence'])
      if len(same)==1 and u32(b,q)==same[0][4]:
       C['sameNameID']+=1;fields.append([q,q+4,'headerStampGap.namedConfigurationIDCopyLE32',['sameName',same[0][4]!=0]])
       for dx in(-4,-2,2,4):
        if u32(b,q+dx)==same[0][4]:shifted.append([h,i,q,dx,'idNonzero'if same[0][4] else 'idZero'])
      clock_field(start+4*cnt+(1 if c<=13000 else 2),'headerStampGap.corroboratedUnixSecondsLE32',{key:val for key,val in source.items()if key!='xmlCreated'})
  if k+16+26<=z:clock_field(k+16+22,'headerTail.corroboratedUnixSecondsLE32',source)
  fields.sort()
  assert all(a<=x<y<=z for x,y,*_ in fields)and all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
  C['newRanges']+=len(fields);C['newBytes']+=sum(y-x for x,y,*_ in fields)
  by[c]+=1;rows.append([h,i,c,a,z,len(b),k,fields, len(before)])
assert proc.wait()==0
if p.mode=='original':assert not W
print(json.dumps(dict(counts=C,bySaveCode=by,rows=sorted(rows),shifted=sorted(shifted)),separators=(',',':'),sort_keys=True))
