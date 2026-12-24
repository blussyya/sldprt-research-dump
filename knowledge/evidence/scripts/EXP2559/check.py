import argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string,headers,manager
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"



R=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']:
  if a==0 and l=='<start>' and r in('configuration.namedNode','cmgrTail.earlierExactFiletimeCopy'):R[h,i].append([c,a,z,r,n])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in R])),p.mode],stdout=subprocess.PIPE)







sys.path.insert(0,str(S/'EXP1166'))
from check_cmgr_alias_and_clock import object_end
C=collections.Counter();by=collections.Counter();rows=[];refused=[]
ROOT=bytes.fromhex('ffff01001400')+b'moConfigurationMgr_c'
NODE=bytes.fromhex('ffff01000c00')+b'moNodeName_c'
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net' and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v)
 if p.mode=='original' and (h,i)not in R:continue
 C['streams']+=1
 bound=None
 if p.mode=='original':
  q=R.pop((h,i));assert len(q)==1;cc,a,z,r,n0=q[0];assert cc==c and n0==len(b);bound=z
 if not b.startswith(ROOT):
  refused.append([h,c,i,'root']);continue
 assert object_end(b,0)==len(ROOT)==26
 if bound is not None:assert bound>=26
 C['root']+=1;by[c]+=1
 C['rootShiftTests']+=3
 C['rootShiftMatches']+=sum(b.startswith(ROOT,d)for d in(1,2,4))
 fields=[[0,26,'managerLiteralClass']]
 hh=[r for r in rr if r[1].endswith('CMgrHdr2')]
 matched=False
 try:
  if len(hh)!=1:raise ValueError('header')
  hdr=base64.b64decode(hh[0][2]);HH={r[4]:r for r in headers(hdr,c)[0]}
  mm=manager(b);nd=mm[0];assert nd[4]==HH[nd[3]][6]
  matched=True
 except (AssertionError,IndexError,KeyError,ValueError,UnicodeError,struct.error):
  refused.append([h,c,i,'header'])
 C['rootAndHeader']+=matched
 if matched and b.startswith(NODE,26):
  assert object_end(b,26)==44 and string(b,44)[0]==80
  assert nd[4]!=string(b,44)[1]
  if bound is not None:assert bound>=44
  C['nextNodeClass']+=1
  C['nodeShiftTests']+=4;C['nodeShiftMatches']+=sum(b.startswith(NODE,26+d)for d in(-4,-2,2,4))
  fields.append([26,44,'nodeNameLiteralClass'])
 rows.append([h,c,i,bound,fields])
assert proc.wait()==0 and not R
assert C['root']==(216 if p.mode=='original'else 1000)
print(json.dumps(dict(counts=C,byCode=by,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
