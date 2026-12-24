"""Check fixed zero bands in the bounded numbered ModelHeader metadata."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','prior'):
    P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
raw=base64.b64decode(sys.stdin.read())if p.prior=='-'else Path(p.prior).read_bytes()
pins={'original':'8fafaf49654e6456d9b1f9b0113b25807359182fc04ab775c75b42abe466b33c','net':'ff4805f38e13164547720354f20e8698c4d4280ab870fdabf8cb31344575d43a'}
assert hashlib.sha256(raw).hexdigest()==pins[p.mode]
W={(r[0],r[1]):r for r in json.loads(lzma.decompress(raw))['rows']}
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Config-N-ModelHeader':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==53261\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
RR=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']:
  if (l,r)in(('headerStamp.prePairModelStampsWord0CopyLE32','headerStamp.modelStampsWord8CopyLE32'),('headerStamp.modelStampsWord8CopyLE32','headerStamp.modelStampsWord0CopyLE32')):RR[h,i].append([c,a,z,n])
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
  b=base64.b64decode(v);cfg=int(m[1])
  h0,i0,c0,cfg0,n,start,end,kind,src,f0=W.pop((h,i))
  assert (h0,i0,c0,cfg0,n)==(h,i,c,cfg,len(b))
  if p.mode=='original':
   assert [c,start,end,len(b)]in RR[h,i]and[c,end+4,end+12,len(b)]in RR[h,i]
  C['checked']+=1
  empty=f0[:-1];j,q,_=f0[-1]
  g=start+4*len(empty);w=j-g;v0=end-q
  assert empty==[[start+4*j0,start+4*j0+4,'modelHeader.stampGapEmptyCString']for j0 in range(len(empty))]
  assert all(b[x:y]==bytes.fromhex('fffeff00')and string(b,x)==(y,'')for x,y,k in empty)
  assert w in(17,18)and v0 in(12,16)and string(b,j)[0]==q
  f1=[[g,g+1,'modelHeader.stampGapZeroBandUnknown'],[j-11,j-4,'modelHeader.stampGapZeroBandUnknown'],[q+4,q+8,'modelHeader.stampGapZeroBandUnknown']]
  if v0==16:f1.append([q+12,end,'modelHeader.stampGapZeroBandUnknown'])
  if not all(b[u:v]==bytes(v-u)for u,v,k in f1):
   C['bandRefused']+=1;refused.append([h,i,c,cfg,'band']);continue
  C['accepted']+=1;C['width'+str(w)]+=1;C['suffix'+str(v0)]+=1;by[c]+=1
  if b[end+4:end+12]==bytes(8):
   C['pairGapZero']+=1;f1.append([end+4,end+12,'modelHeader.stampPairZeroBandUnknown'])
  else:C['pairGapRefused']+=1
  for u,v,k in f1:mapped[k]+=v-u
  for d in(-4,-2,2,4):
   C['shiftTests']+=1;p1=j+d
   if b[p1:p1+3]!=bytes.fromhex('fffeff'):continue
   try:r,t=string(b,p1)
   except errors:continue
   C['shiftMatches']+=r==q
  rows.append([h,i,c,cfg,len(b),start,end,g,j,q,f1])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,mapped=mapped,byCode=by,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
