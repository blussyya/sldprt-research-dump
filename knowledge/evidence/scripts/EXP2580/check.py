"""Check local CStringHandle framing in numbered ModelHeader metadata, without selecting a body."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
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
  if lo!=a+2 or not 0x8000<=u16(b,a)<0xffff or hi+3!=bound or b[hi:bound]!=b'\x02\0\0':
   C['simpleRefused']+=1;continue
  try:z,t=string(b,lo)
  except errors:C['stringRefused']+=1;continue
  if z!=hi or not t or b[lo:lo+3]!=bytes.fromhex('fffeff'):
   C['stringRefused']+=1;continue
  classes={};slot=1;handle=None;references=0
  expectedTypes={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
  for u,v,k in spans:
   if k=='classDeclaration':
    n=u16(b,u+4)
    assert b[u:u+2]==bytes([255])*2 and u+6+n==v
    label=b[u+6:v]
    assert label not in [q[0]for q in classes.values()]
    classes[slot]=(label,u,v)
    if label==b'moCStringHandle_c':handle=slot
    slot+=2
   elif k=='classReference':
    tag=u16(b,u)
    assert tag in expectedTypes and tag&0x7fff in classes and classes[tag&0x7fff][0]==expectedTypes[tag]
    references+=1;slot+=1
  if handle is None or slot!=handle+2 or u16(b,a)!=(0x8000|handle):
   C['allocationRefused']+=1;continue
  assert classes[handle][2]==next(u for u,v,k in spans if k=='fileDefinitionString')
  C['simpleAccepted']+=1;C['typedEarlierRefs']+=references;by[c]+=1
  for d in(-2,-1,1,2):
   C['wrongSlotTests']+=1;C['wrongSlotMatches']+=u16(b,a)==(0x8000|(handle+d))
  fields=[[a,lo,'modelHeader.localCStringHandleTagLE16'],[lo,hi,'modelHeader.opaqueUnicodeCString'],[hi,bound,'modelHeader.externalStringTrailerUnknown']]
  if p.mode=='original'and len(bounds)==2:
   fields.pop(1);C['existingString']+=1
  for u,v,k in fields:mapped[k]+=v-u
  for d in(-4,-2,2,4):
   C['shiftTests']+=1;C['shiftMatches']+=u16(b,a+d)==(0x8000|handle)
   C['stringShiftTests']+=1
   q=lo+d
   if q>=a and b[q:q+3]==bytes.fromhex('fffeff'):
    try:y,v0=string(b,q)
    except errors:continue
    C['stringShiftMatches']+=bool(v0)and y==hi
  rows.append([h,i,c,cfg,len(b),hashlib.sha256(b).hexdigest(),a,lo,hi,bound,handle,references,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,mapped=mapped,byCode=by,rows=sorted(rows),refused=refused),sort_keys=True,separators=(',',':')))
