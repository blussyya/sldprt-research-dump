"""Bound counted ModelHeader metadata strings between prior offset fences."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','simple','long'):
    P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import read as external
pins={
 'original':('98b9e3f110d4742b0fe4852e4b28ffb8dc30a491866308fb019afa6fa9d121f7','f6fd6301582512923003caf7fff63837e72ec52473a22dd76a86090e386260b2'),
 'net':('8d71f7d6346c0276699f5139f3f9835e723fc25af9e38af72a91c206cf6df5ef','741d7edadd1ac9ceb706c3ebac6491170139d4bbb9c4d15d9e34d19be7556b38'),
}[p.mode]
if(p.simple,p.long)==('-','-'):raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:raw=[Path(x).read_bytes()for x in(p.simple,p.long)]
assert tuple(hashlib.sha256(x).hexdigest()for x in raw)==pins
simple,long=[json.loads(lzma.decompress(x))for x in raw]
W={}
for row in simple['rows']:W[row[0],row[1]]=('simple',row)
for row in long['rows']:
    assert(row[0],row[1])not in W
    W[row[0],row[1]]=('long',row)
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Config-N-ModelHeader':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==53261\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
RR={(h,i):(c,a,z,n)for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']if(l,r)==('headerStamp.prePairModelStampsWord0CopyLE32','headerStamp.modelStampsWord8CopyLE32')}
ref=json.loads(lzma.decompress((S/'EXP1475/third-header-stamp.json.xz').read_bytes()))
R={(r[0],r[3]):r for r in ref['rows']if r[1]==p.mode and r[3]>=0 and len(r[6])==1 and not r[7]}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Config-\\d+-ModelHeader)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Config-\\d+-ModelHeader$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"


proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[list(x)for x in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];mapped=collections.Counter();by=collections.Counter()
errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 for i,name,v in rr:
  m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ModelHeader',name,re.I)
  if not m or(h,i)not in W:continue
  b=base64.b64decode(v);cfg=int(m[1]);kind,row=W.pop((h,i))
  assert row[:6]==[h,i,c,cfg,len(b),hashlib.sha256(b).hexdigest()]
  a,lo,hi,bound,handle,refs=row[6:12]
  refrow=R[h,cfg];assert refrow[2]==c and refrow[4]==a and refrow[6]==[[lo,hi,bound]]
  start=bound+4;end=refrow[5]
  if p.mode=='original':assert RR.pop((h,i))==(c,start,end,len(b))
  C['read']+=1
  fields=row[-1]
  if kind=='simple':
   p0,_,_,spans=header(b,c);assert p0==a
   starts=[u for u,v,k in spans if k=='classDeclaration'and b[u+6:v]==b'moCStringHandle_c']
   assert len(starts)==1
   src=starts[0]
  else:
   tags=[u for u,v,k in fields if k=='modelHeader.localExternalClassTagMatchLE16']
   assert len(tags)==1
   src=tags[0]+2
  try:handles,values,sb,ii,k2,z2,label=external(b,src,c)
  except errors:
   C['externalRefused']+=1;refused.append([h,i,c,cfg,kind,'external']);continue
  if len(values)!=2 or handles[1]!=[lo-2,lo,hi]or sb!=hi:
   C['handleRefused']+=1;refused.append([h,i,c,cfg,kind,'handles']);continue
  n0=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
  g=17 if c<=13000 else 18;suf=12 if c<=16000 else 16
  guards=[ii==[[start+4*j,start+4*j+4]for j in range(n0)],
          all(b[u:v]==bytes.fromhex('fffeff00')for u,v in ii),
          k2==start+4*n0+g,z2==end-suf,b[k2:k2+3]==bytes.fromhex('fffeff')]
  if not all(guards):
   C['stampGapRefused']+=1
   refused.append([h,i,c,cfg,kind,'bounds',guards])
   continue
  assert string(b,k2)[0]==z2
  C['accepted']+=1;C[kind]+=1;C['emptyInline']+=len(ii);C['finalNonempty']+=bool(label);by[c]+=1
  f0=[[u,v,'modelHeader.stampGapEmptyCString']for u,v in ii]+[[k2,z2,'modelHeader.stampGapOpaqueUnicodeCString']]
  for u,v,k in f0:
   assert start<=u<v<=end
   mapped[k]+=v-u
   for d in(-4,-2,2,4):
    C['shiftTests']+=1
    q=u+d
    if b[q:q+3]!=bytes.fromhex('fffeff'):continue
    try:r,t=string(b,q)
    except errors:continue
    C['shiftMatches']+=r==v
  rows.append([h,i,c,cfg,len(b),start,end,kind,src,f0])
assert proc.wait()==0 and not W
if p.mode=='original':assert not RR
print(json.dumps(dict(counts=C,mapped=mapped,byCode=by,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
