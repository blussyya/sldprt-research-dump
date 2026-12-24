"""Check fixed zero bands before a bounded CMgr terminal CString."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
R=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']:
  if l=='managerCreationList.filetimeHighThenLow'and r=='<end>':R[h,i].append([c,a,z,r,n])
OR={(h,i):sp[-1][1]for h,i,sp in json.loads(lzma.decompress((S/'EXP584/original-ranges.json.xz').read_bytes()))}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in R])),p.mode],stdout=subprocess.PIPE)
def literal(k):return bytes.fromhex('ffff0100')+struct.pack('<H',len(k))+k.encode()
L=literal('suObList');PROP=literal('moCustomPropertyList')
def listends(b):
 for m in re.finditer(re.escape(L),b):
  p=m.end()
  if p+6>len(b)or b[p:p+2]!=bytes(2):continue
  n=struct.unpack_from('<I',b,p+2)[0];a=p+6;z=a+12*n
  if n<=0 or n>4096 or z>len(b):continue
  t=[]
  for q in range(a,z,12):
   ident,hi,lo=struct.unpack_from('<III',b,q);sec=((hi<<32)+lo)//10000000-11644473600
   if ident==0 or not 800000000<sec<2000000000:break
   t.append((q+4,b[q+4:q+12]))
  if len(t)==n:yield m.start(),z,t
LAYOUT={15000:{76:56,78:58},16000:{78:58},17000:{82:58},18000:{86:58},19000:{90:58}}
def terminal(raw,c,shift=0):
 at=LAYOUT.get(c,{}).get(len(raw))
 if at is None:return
 at+=shift
 if not raw.startswith(bytes.fromhex('fffeff00'),at):return
 try:z,text=string(raw,at)
 except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):return
 if text or z!=at+4 or raw[z:z+12]!=bytes(12)or raw[z+12:z+16]!=bytes([255])*4:return
 extra=len(raw)-(z+16)
 desired=0 if c<=16000 else 4*(c//1000-16)
 if extra!=desired or raw[z+16:]!=bytes(extra):return
 return at,z,z+12,z+16,len(raw)
C=collections.Counter();by=collections.Counter();rows=[];refused=[]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v);C['streams']+=1
 ls=list(listends(b))
 if p.mode=='original':
  wanted=R.pop((h,i));assert len(wanted)==1
  cc,a,z,right,n0=wanted[0];assert cc==c and n0==len(b)==z and OR[h[:8],i]==a
  matching=[(x,t)for x,y,t in ls if y==a];assert len(matching)==1
  tab,t=matching[0]
 else:
  if len(ls)!=1:continue
  tab,a,t=ls[0]
  if b.find(PROP,a)>=0:continue
  z=len(b)
 if z<=a:continue
 C['terminalGaps']+=1
 raw=b[a:z]
 if len(raw)not in LAYOUT.get(c,{}):continue
 C['widthCandidates']+=1
 x=terminal(raw,c)
 if x is None:refused.append([h,c,i,a,z]);continue
 C['accepted']+=1;by[c]+=1
 shifts=[d for d in(-4,-2,2,4)if terminal(raw,c,d)]
 C['shiftTests']+=4;C['shiftMatches']+=len(shifts)
 at,p0,p1,p2,end=x
 # The terminal CString and exact end guard close the later prefix.
 # Use the preexisting earlier-release zero intervals without reading variable words.
 assert raw[:8]==bytes(8) and raw[9:20]==bytes(11) and raw[51:at]==bytes(at-51)
 fields=[[a,a+8,'zeroBandUnknown'],[a+9,a+20,'zeroBandUnknown']]
 if raw[22:50]==bytes(28):
  C['fullMiddleZeroBand']+=1
  fields.append([a+22,a+50,'zeroBandUnknown'])
 else:C['middleBandRefused']+=1
 fields.append([a+51,a+at,'zeroBandUnknown'])
 rows.append([h,c,i,a,z,fields])
 for x,y,k in fields:C[k+'Bytes']+=y-x
assert proc.wait()==0
if p.mode=='original':assert not R
print(json.dumps(dict(counts=C,byCode=by,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
