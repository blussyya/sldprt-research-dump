"""Check Original-derived final journal zero runs against independent Net widths."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Definition':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==97031\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'\nsel=[q for q in raw if q[5:7]==['definition.journalName','<end>']]\nassert len(sel)==209 and sum(q[4]-q[3]for q in sel)==42288\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"

R=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']:
  assert l=='definition.journalName' and r=='<end>';R[h,i].append([c,a,z,n])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Definition)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Definition$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in R])),p.mode],stdout=subprocess.PIPE)

J=struct.pack('<3H',65535,0,11)+b'uoJournal_c'
pat=bytes(2)+(bytes.fromhex('fffeff00')+bytes(2))*3
widths={127,165,181,189,193,199,215,219,223}

C=collections.Counter();by=collections.Counter();rows=[];refused=[];zero=collections.defaultdict(collections.Counter);runs={"127":[[5,16],[23,29]],"165":[[0,6],[7,16],[17,29]],"181":[[3,12],[13,29]],"189":[[0,4],[9,29]],"193":[[5,20],[21,29]],"199":[[0,14],[15,29]],"215":[[0,16]],"219":[[0,12],[17,24]],"223":[[0,8],[13,29]]};passes=collections.Counter()
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net' and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('Definition'));b=base64.b64decode(v)
 assert b.count(J)==1
 a,_=string(b,b.index(J)+len(J));z=len(b);w=z-a
 if p.mode=='original':
  q=R.pop((h,i));assert q==[[c,a,z,z]]
 C['journal']+=1
 if b[a+45:a+65]!=pat:
  refused.append([h,c,i,a,z]);C['refused']+=1;continue
 assert w in widths or p.mode=='net'and w==139
 C['rows']+=1;by[w]+=1
 C['additionalWidth139']+=w==139
 for s in(47,53,59):assert string(b,a+s)==(a+s+4,'')
 C['shiftTests']+=4;C['shiftMatches']+=sum(b[a+45+s:a+65+s]==pat for s in(-4,-2,2,4))
 rr=[]
 assert z-32>=a+65
 for k,v in enumerate(b[z-32:z]):zero[w][k]+=v==0
 for l,r in runs.get(str(w),[]):
  ok=b[z-32+l:z-32+r]==bytes(r-l)
  passes[w,l,r]+=ok;C['runTests']+=1;C['runMatches']+=ok
  rr.append([l,r,ok])
 rows.append([h,c,i,a,z,hashlib.sha256(b).hexdigest(),w,rr])
assert proc.wait()==0 and not R
assert C['rows']==(205 if p.mode=='original'else 939)
if p.mode=='original':
 derived={}
 for w,count in sorted(by.items()):
  zz=[k for k in range(32)if zero[w][k]==count];rr=[]
  for k in zz:
   if rr and k==rr[-1][1]:rr[-1][1]+=1
   else:rr.append([k,k+1])
  derived[str(w)]=[[l,r]for l,r in rr if r-l>=4]
 assert derived==runs
print(json.dumps(dict(counts=C,byWidth=by,runPasses=[[w,l,r,n,by[w]]for(w,l,r),n in sorted(passes.items())],rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
