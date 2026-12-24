import argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
old=json.loads((S/'EXP1489/cnfg-cobject.json').read_bytes())['rows']
new=json.loads((S/'EXP1494/cnfg-cobject-variants.json').read_bytes())['rows']
assert len(old)==58 and len(new)==87 and all(r in new for r in old)
R=collections.defaultdict(list)
for h,i,c,a,z,first,end,packets in new:
 assert c==9000 and first==a+56 and z==end and z==first+14*len(packets)and [r[0]for r in packets]==list(range(first,end,14))
 R[h,i].append([a,z,bool(packets)])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CnfgObjs)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CnfgObjs$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in R])),p.mode],stdout=subprocess.PIPE)
J=b'\xff\xfe\xff\x07'+('CObject').encode('utf-16le')
def check(b,a):
 if not b.startswith(J,a):return False
 try:return string(b,a)==(a+len(J),'CObject')
 except (AssertionError,UnicodeError,ValueError,IndexError,struct.error):return False
def packet(b,a):
 return a+14<=len(b) and b[a+2:a+12]==bytes.fromhex('02000000000000000000')and struct.unpack_from('<H',b,a+12)[0]in(8,128)
C=collections.Counter();rows=[];by=collections.Counter()
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('CnfgObjs'));b=base64.b64decode(v);C['streams']+=1;by[c]+=1
 if p.mode=='original':
  wanted=R.pop((h,i))
  for a,z,nonempty in wanted:
   at=a+36;assert check(b,at)
   n0=len(J);assert n0==18 and at+n0+2==a+56
   shifts=[d for d in(-4,-2,2,4)if check(b,at+d)]
   assert not shifts
   C['checked']+=1;C['empty']+=not nonempty;C['nonempty']+=nonempty;C['shifted']+=len(shifts);C['shiftTests']+=4
   rows.append([h,c,i,a,z,at,at+n0,nonempty])
 else:
  for m in re.finditer(re.escape(J),b):
   a=m.start();assert check(b,a)
   C['exactStringHits']+=1;C['followingPacketShape']+=packet(b,m.end()+2)
   C['shifted']+=sum(check(b,a+d)for d in(-4,-2,2,4));C['shiftTests']+=4
   rows.append([h,c,i,a,m.end(),packet(b,m.end()+2)])
assert proc.wait()==0
if p.mode=='original':assert not R
print(json.dumps(dict(counts=C,byCode=by,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
