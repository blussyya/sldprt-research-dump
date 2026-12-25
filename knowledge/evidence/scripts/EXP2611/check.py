"""Bound four zero runs in the independently checked CMgr prefix metadata."""
import sys,json,lzma,base64,subprocess,struct
from hashlib import sha256
from collections import Counter,defaultdict
from pathlib import Path
S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
mode=sys.argv[4]
def digest(b):return sha256(b).hexdigest()
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
 raw=[]
 for _ in range(2):
  lines=[]
  for l in sys.stdin:
   if l.strip()=='END':break
   lines.append(l.strip())
  raw.append(base64.b64decode(''.join(lines)))
elif len(sys.argv)>5:
 raw=[base64.b64decode(v)for v in sys.argv[5:]]
else:raw=[(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in (2588,2589)]
assert list(map(digest,raw))=={"original":["44f759e8240c37e172c237431da0f7fb2163c81ead189d5a32c6bacbf219c7b8","57852d67996012662a964e8507bd0b6409cb29a3d0aed0ac3d7d674f6c5b1ecb"],"net":["0bb8305aab950de8807c46ee18d8ccceec80fcbc810c95b44d60e4baeaae5d36","677389cd450d21faa566a7e27210b7aee366eae80b8dc2ff3f46487e3cc16ef6"]}[mode]
A,B=[json.loads(lzma.decompress(v))for v in raw]
W={(r[0],r[1]):r for r in A['rows']};F={(r[0],r[1]):r for r in B['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"


p=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps({'rows':[[h]for h,i in W]}),'original'],stdout=subprocess.PIPE)
C=Counter();groups=defaultdict(list);rows=[];refused=[];shifts=Counter()
def maximal(b,a,z):
 return 0<a<z<len(b) and b[a:z]==bytes(z-a) and b[a-1]!=0 and b[z]!=0
for line in p.stdout:
 h,c,rr,H=json.loads(line)
 for i,n,v in rr:
  if not n.endswith('CMgr')or(h,i)not in W:continue
  h0,i0,c0,length,hs,z,t,fields=W.pop((h,i));b=base64.b64decode(v)
  assert c0==c and len(b)==length and digest(b)==hs
  assert b.startswith(bytes.fromhex('ffff01001400')+b'moConfigurationMgr_c')and b[z:z+8]==b[t:t+8]
  assert b[z-50:z-46]==bytes.fromhex('fffeff00')and string(b,z-50)==(z-46,'')
  assert b[z-28:z-14]==bytes(14)
  a,e=z-46,z-28
  D=b[a:e];assert len(D)==18
  groups['second'].append(D);C['secondScope']+=1
  ranges=[[a+3,a+5],[a+14,a+16]]
  assert len(D)==18 and all(maximal(b,x,y)for x,y in ranges)
  for dx in(-4,-2,2,4):
   C['secondPairShiftTests']+=1;shifts['secondPair']+=all(maximal(b,x+dx,y+dx)for x,y in ranges)
  for x,y in ranges:
   for d0 in(-4,-2,2,4):
    C['secondShiftTests']+=1;shifts['second']+=maximal(b,x+d0,y+d0)
   C['secondBytes']+=y-x
   rows.append([h,i,c,length,hs,a,e,x,y,'second'])
  if z==147:
   C['firstWidth147']+=1
   assert b[44:48]==bytes.fromhex('fffeff00')and string(b,44)==(48,'')
   if (h,i)not in F:
    assert not H or struct.unpack_from('<I',b,79)[0]!=H[0][0]
    C['firstReleaseRefused']+=1;refused.append([h,i,c,z]);continue
   assert F.pop((h,i))[:7]==[h,i,c,length,hs,z,t]
   assert H and struct.unpack_from('<I',b,79)[0]==H[0][0]
   C['firstScope']+=1;B0=b[26:44];groups['first'].append(B0)
   assert B0!=D
   for dx in(-4,-2,2,4):
    C['firstPairShiftTests']+=1;shifts['firstPair']+=all(maximal(b,x+dx,y+dx)for x,y in ((26,35),(40,44)))
   for x,y in ((26,35),(40,44)):
    assert maximal(b,x,y)
    for dx in(-4,-2,2,4):
     C['firstShiftTests']+=1;shifts['first']+=maximal(b,x+dx,y+dx)
    C['firstBytes']+=y-x
    rows.append([h,i,c,length,hs,26,44,x,y,'first'])
assert p.wait()==0 and not W and not F
first=groups['first'];second=groups['second']
assert len(set(first))==1
# The second block has the same masked bytes in every checked width.
assert len({x[:5]+x[6:]for x in second})==1
C['firstDistinctBlocks']=len(set(first));C['secondDistinctBlocks']=len(set(second))
C['secondVariableOffsets']=sum(len({x[k]for x in second})>1 for k in range(18))
print(json.dumps(dict(counts=C,shifted=shifts,priorProofSHA256=list(map(digest,raw)),rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
