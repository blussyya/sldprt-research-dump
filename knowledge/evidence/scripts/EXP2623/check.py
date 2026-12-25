"""Check current standard property-short bridges against earlier checked local class allocations."""
import sys,json,lzma,base64,subprocess,struct,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP191'));from manager import string
mode=sys.argv[4]
ids=(2536,2538,2540,2542)
P=[base64.b64decode(x)for x in sys.argv[5:]]if len(sys.argv)>5 else [(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in ids]
assert [sha256(x).hexdigest()for x in P]=={"original":["12f90548791140dbcb862e0ec3feee78b0916581360cc85647ca94e6f7843777","2fcc87927629acef7156d78ea9541704737aacb9d4710fd27a566062634ec51d","8b59361744b27abc131a07c39d856f99b73a9e8ceef399834dc2bd4f7c75822c","66b770a88740c91d3249ef3abf9297ed3a7b9de745b32e81e485c30e5ac8b774"],"net":["dc9e6acedd8ec64635deb2eb093597dd2d373250527e83128c380fb7c81560b0","24a1c4e548e42d3682971bbaa7edf44949605640d97ff2baa0afb89791f7abb9","72ef54e7a22018fdf71929c616fde0e4d06ef7dfa16d963c2e66da8b8b15d332","aaf90fc3c05ea3797b0bc23188ca3669406c9d41f8ad018d6aad9eb0b3e4aed5"]}[mode]
A,D,B,E=[json.loads(lzma.decompress(x))for x in P]
W=collections.defaultdict(dict)
for h,i,c,n,hs,lo,hi,kind,fields in A['rows']:
 if kind=='shortBridge':
  fs=[(a,z)for a,z,k in fields if k=='cusProps.boundedOpaqueUnicodeCString']
  assert len(fs)==3 and fs[2][0]-fs[1][1]==18
  q=fs[1][1];W[h][i,q]=[c,n,hs,lo,hi,fs,2536]
for h,i,c,n,hs,group,lo,hi,kind,fields in B['rows']:
 if kind=='shortBridge':
  fs=[(a,z)for a,z,k in fields if k=='cusProps.boundedOpaqueUnicodeCString']
  assert len(fs)==3 and fs[2][0]-fs[1][1]==18
  q=fs[1][1];assert(i,q)not in W[h];W[h][i,q]=[c,n,hs,lo,hi,fs,2540]
direct={}
for h,i,c,n,hs,lo,hi,q,k,seq,immediate,fields in D['rows']:
 if immediate:
  value=(seq[-1][1]+2,13,n,hs)
  assert direct.setdefault((h,i),value)==value
refused={(h,i,a)for h,i,c,a,*_ in E['refused']}
delayed={}
for h,i,c,apEnd,at,slot,trace,count in E['allocations']:
 if(h,i,at)not in refused:
  assert(h,i)not in delayed;delayed[h,i]=(at,slot,trace,count)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"

proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
T=bytes.fromhex('ffff0100')+struct.pack('<H',len('moCusPropStringElem_c'))+b'moCusPropStringElem_c'
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
C=collections.Counter();by=collections.Counter();rows=[];bad=[];shifts=collections.Counter();checked=[];shapeRows=[];shapeShift=collections.Counter()
for line in proc.stdout:
 h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CusProps'));b=base64.b64decode(v)
 for (ii,q),(cc,n,hs,lo,hi,fs,exp)in W.pop(h).items():
  assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
  assert b[q+12:q+16]==bytes.fromhex('0b800100')and b[q+18:q+21]==bytes.fromhex('fffeff')
  C['standardBridges']+=1;by[exp]+=1
  assert string(b,q+18)[0]==fs[2][1]
  tag=u16(b,q+16);valid=0x8000<=tag<0xffff
  C['oneLead']+=u16(b,q+14)==1;C['shortTagBits']+=valid
  if valid:
   shapeRows.append([h,i,c,n,hs,lo,hi,q+14,q+18,exp])
   for dx in(-4,-2,2,4):
    C['shapeShiftTests']+=1
    shapeShift[dx]+=b[q+12+dx:q+16+dx]==bytes.fromhex('0b800100')and 0x8000<=u16(b,q+16+dx)<0xffff and b[q+18+dx:q+21+dx]==bytes.fromhex('fffeff')
  known=direct.get((h,i));delay=delayed.get((h,i));assert not(known and delay)
  if known:
   at,slot,n0,hs0=known;assert(n0,hs0)==(n,hs);reason='direct'
  elif delay:
   at,slot,*_=delay;reason='delayed'
  else:bad.append([h,i,c,lo,hi,q,'noEarlierAllocation']);continue
  assert b[at:at+len(T)]==T
  if at>=q+16:bad.append([h,i,c,lo,hi,q,'laterDeclaration']);continue
  C['earlierAllocation']+=1
  if u16(b,q+16)!=0x8000+slot:bad.append([h,i,c,lo,hi,q,'differentAlias']);continue
  C['exactEarlierAlias']+=1;C[reason]+=1
  for dx in(-4,-2,2,4):
   C['shiftTests']+=1;shifts[dx]+=u16(b,q+16+dx)==0x8000+slot
  rows.append([h,i,c,n,hs,lo,hi,q,q+14,q+18,at,slot,reason,exp])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,bySource=by,shifted=shifts,rows=sorted(rows),refused=sorted(bad),shapeRows=sorted(shapeRows),shapeShifted=shapeShift),sort_keys=True,separators=(',',':')))
