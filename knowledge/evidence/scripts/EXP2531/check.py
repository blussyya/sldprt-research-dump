import datetime,argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string,headers,manager
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import EXTERNAL,read as extread,simple_name,declaration
sys.path.insert(0,str(S/'EXP584'));from manager_creation_lists import LIST,layout,clock,ERRORS
sys.path.insert(0,str(S/'EXP585'));from manager_property_lists import rows as property_rows
PROPERTY=declaration('moCustomPropertyList')
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nsel=[q for q in raw if q[6]=='managerPropertyList.class']\nassert len(sel)==59 and sum(q[4]-q[3]for q in sel)==15274\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"
rank=subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'])
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n,k in json.loads(rank)['rows']:W[h].append((i,c,a,z,n,r))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|Header2|CMgrHdr2|ModelStamps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();rows=[];shifted=[];refused=[]
errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u16(b,q):return struct.unpack_from('<H',b,q)[0]
def u32(b,q):return struct.unpack_from('<I',b,q)[0]
for line in proc.stdout:
 h,c,rr,H=json.loads(line);d={i:(n,base64.b64decode(v))for i,n,v in rr}
 b0=[(i,b)for i,(n,b)in d.items()if n.endswith('CMgr')];assert len(b0)==1
 i,b=b0[0];hdr=[b for _,(n,b)in d.items()if n.endswith('Header2')];logs=collections.defaultdict(set)
 sources=collections.defaultdict(set)
 if len(hdr)==1:
  try:_,_,ls,sps=header(hdr[0],c)
  except errors:ls=[];sps=[]
  for x,y,k in sps:
   if k in ('fileDefinitionString','string','featureName'):
    _,t=string(hdr[0],x)
    if t:sources[k].add(t)
  for key,name,stamps in ls:
   for r in stamps:logs[key].add(r[4])
 conf=[b for _,(n,b)in d.items()if n.endswith('CMgrHdr2')];heads={}
 try:heads={r[4]:r for r in headers(conf[0],c)[0]}if len(conf)==1 else {};nodes=manager(b)
 except errors:nodes=[]
 ss=[b for _,(n,b)in d.items()if n.endswith('ModelStamps')];stamps=struct.unpack_from('<III',ss[0])if len(ss)==1 and len(ss[0])>=12 else ()
 for m in re.finditer(re.escape(EXTERNAL),b):
  try:handles,values,body,inline,at,stop,label=extread(b,m.end(),c)
  except errors:continue
  if len(values)==2:
   for k,t in zip(('extPath','extName'),values):
    if t:sources[k].add(t)
  if label:sources['extConfig'].add(label)
 lit=[]
 for m in LIST.finditer(b):
  q=layout(b,m.end())
  if q:
   n,a,z=q;lit.append((m.start(),m.end(),n,a,z))
 named=sorted(nodes)
 if p.mode=='original':
  windows=W.pop(h,[])
  assert all(ii==i and code==c and n==len(b)for ii,code,a,z,n,r in windows)
 else:
  windows=[]
  for m in re.finditer(re.escape(PROPERTY),b):
   z=m.start()
   prior=[u[0]for u in named if u[0]<z]
   a=prior[-1]if prior else 0
   windows.append((i,c,a,z,len(b),'managerPropertyList.class'))
 # First validate the literal property table and counted label. Only compare text in memory.
 candidates=[]
 for _,_,a,z,_,r in windows:
  C['propertyFences']+=1
  if not b.startswith(PROPERTY,z):
   C['classRefused']+=1;refused.append([h,i,c,a,z,'class']);continue
  n=u32(b,z+len(PROPERTY));start=z+len(PROPERTY)+4
  if n==0:ok=start+2<=len(b)and 0x8000<=u16(b,start)<65535
  else:
   try:_,_,stop=property_rows(b,start,n);ok=True
   except errors:ok=False
  if not ok:
   C['rowsRefused']+=1;refused.append([h,i,c,a,z,'rows']);continue
  C['propertyRowsBound']+=1
  opts=[];j=b.find(bytes.fromhex('fffeff'),a,z)
  while j>=0:
   try:q,t=string(b,j)
   except errors:q,t=0,''
   if q==z and (t.endswith('@User Generated')or t.endswith(':User Generated'))and len(t)>len('@User Generated'):opts.append([j,t])
   j=b.find(bytes.fromhex('fffeff'),j+1,z)
  if len(opts)!=1:
   C['labelRefused']+=1;refused.append([h,i,c,a,z,'label']);continue
  j,t=opts[0]
  if t.endswith('@User Generated'):
   kind='document';prefix=t.removesuffix('@User Generated');ownerId=None
  else:
   kind='configuration'
   possible=[r0 for r0 in heads.values()if t.endswith(':'+r0[6]+':User Generated')]
   owner=[u for u in named if u[0]<j]
   if len(possible)!=1 or not owner or owner[-1][3]!=possible[0][4]or owner[-1][4]!=possible[0][6]:
    C['configurationRefused']+=1;refused.append([h,i,c,a,z,'configuration',len(possible),owner[-1][3]if owner else None,possible[0][4]if len(possible)==1 else None,bool(owner)and len(possible)==1 and owner[-1][4]==possible[0][6]]);continue
   prefix=t.removesuffix(':'+possible[0][6]+':User Generated');ownerId=possible[0][4]
  if not prefix:
   C['emptyPrefixRefused']+=1;refused.append([h,i,c,a,z,'emptyPrefix']);continue
  candidates.append([a,z,j,n,kind,prefix,ownerId])
 docPrefixes={r[5]for r in candidates if r[4]=='document'}
 for a,z,j,n,kind,prefix,ownerId in candidates:
  C['labels']+=1;C[kind+'Labels']+=1;C[kind+'Bytes']+=z-j
  C[kind+'EmptyProperties']+=n==0
  priorCreation=[t for t in lit if t[4]<=j]
  if priorCreation:
   p0=max(t[4]for t in priorCreation)
   C[kind+'CreationEnd20']+=j-p0==20
  ext=prefix in sources['extName']
  headerName=any(simple_name(prefix)==simple_name(x)for x in sources['fileDefinitionString'])
  externalPath=any(simple_name(prefix)==simple_name(x)for x in sources['extPath'])
  docMatch=kind=='configuration'and prefix in docPrefixes
  C[kind+'HeaderFileDefAvailable']+=bool(sources['fileDefinitionString'])
  C[kind+'HeaderBasename']+=headerName
  C[kind+'ExternalNameAvailable']+=bool(sources['extName'])
  C[kind+'ExternalNameExact']+=ext
  C[kind+'ExternalPathAvailable']+=bool(sources['extPath'])
  C[kind+'ExternalPathNormalized']+=externalPath
  C[kind+'PrefixAlsoConfigurationName']+=any(prefix==r0[6]or prefix==r0[7]for r0 in heads.values())
  if kind=='configuration':
   C['configurationDocPrefixComparable']+=bool(docPrefixes);C['configurationDocPrefixExact']+=docMatch
  for dx in(-4,-2,2,4):
   k=j+dx
   if k<a or b[k:k+3]!=bytes.fromhex('fffeff'):continue
   try:q,t=string(b,k)
   except errors:continue
   if q==z and (t.endswith('@User Generated')or t.endswith(':User Generated')):shifted.append([h,i,j,dx])
  by[c]+=1;rows.append([h,i,c,a,z,len(b),j,n,kind,ext,headerName,externalPath,docMatch,ownerId])
assert proc.wait()==0
if p.mode=='original':assert not W
print(json.dumps(dict(counts=C,bySaveCode=by,rows=sorted(rows),refused=sorted(refused),shifted=sorted(shifted)),separators=(',',':'),sort_keys=True))
