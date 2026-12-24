import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Definition':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==97031\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'\nprint(json.dumps(raw,separators=(',',':')))\n"
rank=subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'])
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n,k in json.loads(rank):W[h].append((i,c,a,z,l,r,n))
R={r['file']:r for r in json.loads(lzma.decompress((S/f'EXP1580/material-{p.mode}.json.xz').read_bytes()))['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Definition)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Definition$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in R])),'original'],stdout=subprocess.PIPE)
M=struct.pack('<3H',65535,1,len('PWMaterialProperties_c'))+b'PWMaterialProperties_c'
J=struct.pack('<3H',65535,0,len('uoJournal_c'))+b'uoJournal_c'
C=collections.Counter();rows=[];by=collections.Counter();shifted=[];unchained=[]
errors=(AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error)
def u32(b,q):return struct.unpack_from('<I',b,q)[0]
def wide(b,j,z):
 if b[j:j+3]!=bytes.fromhex('fffeff'):raise ValueError
 q,t=string(b,j);assert q<=z
 return q,t
def shape(b,j,z):
 try:
  q,t=wide(b,j,z)
  if not t:return None
  e,v=wide(b,q,z)
  if v or e!=q+4:return None
  f,w=wide(b,q+340,z)
  if w or f!=q+344:return None
  k,x=wide(b,q+412,z)
  if not x:return None
  aa,v=wide(b,k+16,z)
  if v or aa!=k+20:return None
  bb,v=wide(b,k+40,z)
  if v or bb!=k+44:return None
  return [[j,q],[q,e],[q+340,f],[q+412,k],[k+16,aa],[k+40,bb]]
 except errors:return None
for line in proc.stdout:
 h,c,rr,H=json.loads(line);d={i:(n,b)for i,n,b in rr};rec=R.pop(h)
 i=rec['stream'];name,x=d[i];b=base64.b64decode(x);p0,m=rec['materialClass']
 a,_=string(b,b.index(J)+len(J));assert b[p0:m]==M and m+4<=len(b)and u32(b,m)==1 and a==rec['journalEnd']
 C['classFrames']+=1;z=len(b)
 candidates=[]
 for q in range(m+4,z-3):
  if b[q:q+3]!=bytes.fromhex('fffeff'):continue
  x=shape(b,q,z)
  if x:candidates.append(x)
 chain=[];j=m+148
 while (x:=shape(b,j,z))is not None:
  chain.append(x);j=x[-1][1]+162
 C['scannedBlocks']+=len(candidates);C['chainedBlocks']+=len(chain);C['firstFrame']+=bool(chain)
 C['unjoinedBlocks']+=len(candidates)-len(chain)
 for r in candidates:
  if r not in chain:unchained.append([h,i,c,r[0][0]])
 fields=[[p0,m,'definitionMaterial.materialPropertiesClassDeclaration',['PWMaterialProperties_c']]]
 for r in chain:
  for j,k in r:
   _,t=wide(b,j,z)
   label='definitionMaterial.framedCountedUnicodeCStringUnknownRole' if t else 'definitionMaterial.framedEmptyCString'
   fields.append([j,k,label,['block']])
 if chain and c==4400 and z-chain[-1][-1][1]==40:
  tt=[z-k for k in(28,22,16)]
  if all(b[t:t+4]==bytes.fromhex('fffeff00')and string(b,t)==(t+4,'')for t in tt):
   C['terminalTriples']+=1
   fields.extend([t,t+4,'definitionMaterial.framedEmptyCString',['terminal']]for t in tt)
 fields.sort();assert all(a<=j<k<=z for j,k,*_ in fields)and all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
 for j,k,label,_ in fields:
  if label.endswith('ClassDeclaration'):continue
  for dx in(-4,-2,2,4):
   if j+dx>=m and b[j+dx:j+dx+3]==bytes.fromhex('fffeff'):
    try:q,t=wide(b,j+dx,z)
    except errors:continue
    if q==k:shifted.append([h,i,j,dx])
 C['fieldBytes']+=sum(k-j for j,k,*_ in fields);C['fieldRanges']+=len(fields)
 by[c]+=1;rows.append([h,i,c,a,z,p0,m,fields,len(chain)])
assert proc.wait()==0 and not R
print(json.dumps(dict(counts=C,bySaveCode=by,rows=sorted(rows),shifted=sorted(shifted),unchained=sorted(unchained)),separators=(',',':'),sort_keys=True))
