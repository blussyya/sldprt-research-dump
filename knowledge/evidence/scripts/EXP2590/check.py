"""Check lead words in the remaining independently counted CusProps lists."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','lists','ordinals'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
paths=(p.names,p.lists,p.ordinals)
if paths==('-','-','-'):
 lines=[]
 for line in sys.stdin:
  if line.strip()=='END':break
  lines.append(line.strip())
 raws=[base64.b64decode(x)for x in json.loads(''.join(lines))]
else:raws=[Path(x).read_bytes()for x in paths]
pins={
'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578','75904fab6fabe39bd6cb588f1471a33054410cec3fc8757a9668537229843ce3'),
'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925','77c27e45bb659c766341d4e97d7b76f7d0ddc6a9e0a00d0b4f659700dd226062')}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raws)==pins
names,lists,ordinals=[json.loads(lzma.decompress(x))for x in raws]
W={r[0]:r for r in names['rows']};G=collections.defaultdict(list);extra=collections.defaultdict(dict)
for r in lists['groupRows']:G[r[0]].append(r)
for h,i,c,a,z,ids in lists['nameRows']:extra[h][a]=z
old={(h,i,a)for h,i,c,n,hs,at,begin,bound,count,starts,fields in ordinals['rows']for a in starts}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in G])),'original'],stdout=subprocess.PIPE)
def literal(k):return bytes.fromhex('ffff0100')+struct.pack('<H',len(k))+k.encode('ascii')
L=literal('moAdvCusPropList_c');A=literal('moAdvCusProp_c');T=literal('suObList')
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def u32(b,a):return struct.unpack_from('<I',b,a)[0]
C=collections.Counter();by=collections.Counter();markerCounts=collections.Counter();proof=[]
for line in proc.stdout:
 h,c,raw,H=json.loads(line)
 i,n,v=next(r for r in raw if r[1].endswith('CusProps'));b=base64.b64decode(v)
 _,ii,cc,length,hs,priorSpans,nameRows=W[h]
 assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hs)
 ends=dict(nameRows)|extra[h]
 for h0,i0,c0,kind,head,at,bound,count,starts,vals,fields0 in G.pop(h):
  assert (h,i,c)==(h0,i0,c0)and u16(b,at)==count==len(starts)==len(vals)
  if kind=='literal':
   assert b[at-len(L):at]==L and b[at-len(L)-2-len(T):at-len(L)-2]==T and u16(b,at-len(L)-2)==1 and b[at+2:at+2+len(A)]==A
  else:assert kind=='short'and at==head+6 and b[head:head+6]==bytes.fromhex('078001000980')and b[at+2:at+4]==bytes.fromhex('0b80')
  candidates=[]
  for a in range(at+2,bound-3):
   if a<8 or b[a:a+3]!=bytes.fromhex('fffeff')or u32(b,a-4)not in(9,11,41,43,73):continue
   w=b[a+3]
   if not 1<=w<=254:continue
   z=a+4+2*w
   if z+4<=bound and b[z:z+4]==bytes(4):candidates.append(a)
  assert candidates==starts and [u32(b,a-8)for a in starts]==vals
  fields=[]
  C['groups']+=1
  for a,w in zip(starts,vals):
   z,_=string(b,a);assert z==ends[a]and z+4<=bound
   if(h,i,a)in old:C['priorOrdinalScope']+=1;continue
   marker=u32(b,a-4);assert marker in(9,11,41,43,73)
   markerCounts[marker]+=1;C['newSlots']+=1
   C['newConfigName']+=a in extra[h];C['new'+kind+'Slots']+=1
   C['nonZeroBasedListSlot']+=vals!=list(range(count))
   fields.append([a-4,a,'cusProps.guardedNameLeadWordUnknownLE32'])
   for d in(-4,-2,2,4):
    C['shiftedTests']+=1
    pair=u32(b,a-8+d)==w and u32(b,a-4+d)==marker
    C['shiftedPairMatches']+=pair
    C['shiftedPairAndCStringMatches']+=pair and b[a+d:a+d+3]==bytes.fromhex('fffeff')
  if fields:
   C['newGroups']+=1;by[c]+=1
   proof.append([h,i,c,length,hs,kind,at,bound,count,fields])
assert proc.wait()==0 and not G
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,byCode=by,markerCounts=markerCounts,rows=sorted(proof)),sort_keys=True,separators=(',',':')))
