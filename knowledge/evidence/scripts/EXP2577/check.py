"""Frame the counted strings and literal metadata classes in Printing."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Printing':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==2806\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
R={(h,i):(c,a,z,n)for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Printing)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Printing$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"


proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in R])),p.mode],stdout=subprocess.PIPE)
sys.path.insert(0,str(S/'EXP191'))
from manager import string
ROOT=b'\xff\xff\x00\x00\x11\x00uoPrintMainData_c'
FOOT=b'\xff\xff\x01\x00\x0e\x00headerFooter_c'
def frame(b,a):
 if a+4>len(b)or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
 z=a+4+2*b[a+3]
 if z>len(b):return None
 try:r,t=string(b,a)
 except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):return None
 return (a,z,t)if r==z else None
C=collections.Counter();rows=[];mapped=collections.Counter();by=collections.Counter();refused=[]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('Printing'));b=base64.b64decode(v)
 if p.mode=='original':assert R.pop((h,i))==(c,0,len(b),len(b))
 C['streams']+=1
 assert b.startswith(ROOT)
 f=frame(b,len(ROOT));assert f and f[2]
 z=f[1];q=z+48
 fields=[[0,len(ROOT),'printing.rootLiteralClass'],[len(ROOT),z,'printing.opaqueUnicodeCString']]
 C['rootClass']+=1;by[c]+=1
 for d in(1,2,4):
  C['rootShiftTests']+=1;C['rootShiftMatches']+=b.startswith(ROOT,d)
 for d in(-4,-2,2,4):
  r=frame(b,len(ROOT)+d);C['stringShiftTests']+=1;C['stringShiftMatches']+=r is not None and r[1]==z
 if len(b)==z+52 and not b.startswith(FOOT,q):
  C['rootOnly']+=1
  for a,z0,k in fields:mapped[k]+=z0-a
  rows.append([h,i,c,len(b),hashlib.sha256(b).hexdigest(),'rootOnly',z,None,fields])
  continue
 assert b.startswith(FOOT,q)
 C['footerShape']+=1
 fields.append([q,q+len(FOOT),'printing.headerFooterLiteralClass'])
 for d in(-4,-2,2,4):
  C['footerShiftTests']+=1;C['footerShiftMatches']+=b.startswith(FOOT,q+d)
 p0=q+len(FOOT);groups=[]
 for j in range(2):
  ff=[]
  for k in range(4):
   r=frame(b,p0);assert r;ff.append(r);p0=r[1]
  groups.append(ff)
  if j==0:p0+=70 if c<=13000 else 74
 assert p0+(68 if c<=13000 else 72)==len(b)
 assert all(not r[2]for r in groups[0][:3])
 A,B=groups[0][3],groups[1][3]
 assert len(A[2])==len(B[2])==14 and b[A[0]:A[1]]==b[B[0]:B[1]]
 C['exactFourthStringCopy']+=1
 for j,ff in enumerate(groups):
  for k,(a,z0,t)in enumerate(ff):
   C['groupStrings']+=1;C['emptyGroupStrings']+=not t
   fields.append([a,z0,'printing.exactFourthCStringCopy'if j==1 and k==3 else 'printing.opaqueUnicodeCString'])
   for d in(-4,-2,2,4):
    r=frame(b,a+d);C['stringShiftTests']+=1;C['stringShiftMatches']+=r is not None and r[1]==z0
 for a,z0,k in fields:mapped[k]+=z0-a
 rows.append([h,i,c,len(b),hashlib.sha256(b).hexdigest(),'headerFooter',z,q,fields])
assert proc.wait()==0 and(p.mode=='net'or not R)
print(json.dumps(dict(counts=C,mapped=mapped,byCode=by,rows=sorted(rows),refused=refused),sort_keys=True,separators=(',',':')))
