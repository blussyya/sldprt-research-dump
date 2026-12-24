import xml.etree.ElementTree as ET,datetime,argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string,headers
sys.path.insert(0,str(S/'EXP1166'));from check_cmgr_alias_and_clock import windows_seconds,PREFIXES
clockrows=collections.defaultdict(list)
for r in json.loads(lzma.decompress((S/('EXP1166/'+p.mode+'-cmgr-clocks.json.xz')).read_bytes())):clockrows[r[0]].append(r)
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nsel=[q for q in raw if q[5:7]==['headerStamp.prePairModelStampsWord0CopyLE32','headerStamp.modelStampsWord8CopyLE32']]\nassert len(sel)==195 and sum(q[4]-q[3]for q in sel)==10318\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"
rank=subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'])
W={(h,i):(c,a,z,n)for h,i,c,a,z,_,_,n,_ in json.loads(rank)['rows']}
ref=json.loads(lzma.decompress((S/'EXP1475/third-header-stamp.json.xz').read_bytes()))
R={r[0]:r for r in ref['rows'] if r[1]==p.mode and r[3]==-1 and len(r[6])==1 and not r[7]}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|ModelStamps|CMgrHdr2|CMgr)|docProps\\/core\\.xml|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();rows=[];refused=[];shifted=[]
errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u32(b,q):return struct.unpack_from('<I',b,q)[0]
for line in proc.stdout:
 h,c,rr,H=json.loads(line);d={i:(n,base64.b64decode(v))for i,n,v in rr}
 ss=[b for _,(n,b) in d.items()if n.endswith('ModelStamps')]
 if len(ss)!=1 or len(ss[0])<12:continue
 st=ss[0];v0,v1,v2=struct.unpack_from('<III',st)
 conf=[b for _,(n,b)in d.items()if n.endswith('CMgrHdr2')]
 try:configs=headers(conf[0],c)[0]if len(conf)==1 else []
 except errors:configs=[]
 for i,(name,b)in d.items():
  if not re.fullmatch(r'(?:Contents/)?Header2',name,re.I):continue
  if p.mode=='original' and (h,i)not in W:continue
  if h not in R:continue
  refrow=R[h];end,_,logs,_=header(b,c);assert refrow[2]==c and refrow[4]==end
  a=refrow[6][0][2]+4;z=refrow[5]
  assert u32(b,a-4)==v0 and u32(b,z)==v2 and u32(b,z+12)==v0
  if p.mode=='original':
   cc,aa,zz,n=W.pop((h,i));assert(cc,aa,zz,n)==(c,a,z,len(b))
  C['checked']+=1
  count=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
  prefix=[[a+4*k,a+4*k+4]for k in range(count)]
  if not all(b[x:y]==bytes.fromhex('fffeff00')and string(b,x)==(y,'')for x,y in prefix):
   C['prefixRefused']+=1;refused.append([h,i,c,a,z,'prefix']);continue
  j=a+4*count+(17 if c<=13000 else 18)
  if b[j:j+3]!=bytes.fromhex('fffeff'):
   C['nameMarkerRefused']+=1;refused.append([h,i,c,a,z,'marker']);continue
  try:q,t=string(b,j)
  except errors:C['nameReadRefused']+=1;refused.append([h,i,c,a,z,'string']);continue
  if q!=z-(12 if c<=16000 else 16):
   C['nameBoundRefused']+=1;refused.append([h,i,c,a,z,'bound']);continue
  act=[r for r in configs if r[3]==1]
  same=bool(t)and len(act)==1 and t==act[0][6]
  sibling=bool(t)and any(r[3]!=1 and r[6]==t for r in configs)
  typ='empty' if not t else 'activeName'if same else 'siblingName'if sibling else 'other'
  C['framed']+=1
  sameNamed=[r for r in configs if t and r[6]==t]
  C['nonemptyName']+=bool(t);C['emptyName']+=not t
  C['nameUnique']+=len(sameNamed)==1
  idMatch=len(sameNamed)==1 and u32(b,q)==sameNamed[0][4]
  idNonzero=idMatch and sameNamed[0][4]!=0
  if idMatch:
   C['namedIDExact']+=1;C['namedIDNonzero']+=idNonzero
   C['namedIDInactive']+=sameNamed[0][3]!=1
   for dx in(-4,-2,2,4):
    if u32(b,q+dx)==sameNamed[0][4]:
     shifted.append([h,i,q,dx,'idNonzero'if idNonzero else 'idZero'])
     C['shiftIDNonzero'if idNonzero else 'shiftIDZero']+=1
  elif t:C['namedIDRefused']+=1
  tick=a+4*count+(1 if c<=13000 else 2)
  x=u32(b,tick);y=u32(b,q+8)
  assert tick+4==j-12
  dates={int(datetime.datetime.fromisoformat(t0.replace('Z','+00:00')).timestamp())for v,t0,created,d0 in H if t0}
  clocks={r[4]for lw,name,stamps in logs for r in stamps}
  doc=[b0 for _,(n,b0)in d.items()if n=='docProps/core.xml'];times={}
  if len(doc)==1:
   assert bytes.fromhex('3c21444f4354595045')not in doc[0]
   try:root=ET.fromstring(doc[0])
   except ET.ParseError:root=None
   if root is not None:
    for elem in root.iter():
     role=elem.tag.rsplit('}',1)[-1]
     if role not in('created','modified')or not elem.text:continue
     try:stamp=int(datetime.datetime.fromisoformat(elem.text.replace('Z','+00:00')).timestamp())
     except ValueError:continue
     times.setdefault(role,set()).add(stamp)
  source={'xmlModified':times.get('modified',set()),'history':dates,'log':clocks}
  for label,ts in source.items():
   if ts:C[label+'Compared']+=1
   C[label+'FirstExact']+=x in ts
   C[label+'LastExact']+=y in ts
  ts=source['xmlModified']
  if ts:
   C['xmlModifiedFirstLatest']+=x==max(ts)
   C['xmlModifiedFirstEarliest']+=x==min(ts)
   C['xmlModifiedFirstWithinSecond']+=min(abs(x-t0)for t0 in ts)<=1
   C['xmlModifiedFirstWithinMinute']+=min(abs(x-t0)for t0 in ts)<=60
  if times.get('created'):
   C['xmlCreatedCompared']+=1;C['xmlCreatedFirstExact']+=x in times['created'];C['xmlCreatedLastExact']+=y in times['created']
  matches=sorted(l for l,ts in source.items()if x in ts)
  if matches:
   C['firstClockExact']+=1
   for dx in(-4,-2,2,4):
    if u32(b,tick+dx)==x:
     shifted.append([h,i,tick,dx,'clock']);C['shiftClock']+=1
  cm=[(ii,bb)for ii,(name,bb)in d.items()if name.endswith('CMgr')and not name.endswith('CMgrHdr2')]
  if len(cm)==1 and clockrows[h[:8]]:
   ii,cb=cm[0]
   for rr0 in clockrows[h[:8]]:
    hh,ci,cc,cid,order,_,pclock,at,*_=rr0
    if ci!=ii or cc!=c:continue
    if cb[pclock:pclock+18]not in PREFIXES or cb[at-4:at]!=b'\xff'*4 or cb[at+8:at+10]!=b'\x02\0':continue
    sec=windows_seconds(cb,at);C['cmgrCompared']+=1
    C['cmgrFirstExact']+=x==sec;C['cmgrLastExact']+=y==sec
    if len(act)==1 and cid==act[0][4]:
     C['cmgrActiveCompared']+=1;C['cmgrActiveFirstExact']+=x==sec;C['cmgrActiveLastExact']+=y==sec
  by[c]+=1
  rows.append([h,i,c,a,z,len(b),j,q,typ,idMatch,idNonzero,tick,matches])
assert proc.wait()==0
if p.mode=='original':assert not W
print(json.dumps(dict(counts=C,bySaveCode=by,rows=sorted(rows),refused=sorted(refused),shifted=sorted(shifted)),separators=(',',':'),sort_keys=True))
