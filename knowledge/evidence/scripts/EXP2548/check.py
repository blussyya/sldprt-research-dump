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
def load(k):return {r['file']:r for r in json.loads(lzma.decompress((S/k).read_bytes()))['rows']}
O=load('EXP1020/checked-own.json.xz');V=load('EXP1022/checked.json.xz');P=load('EXP1028/checked.json.xz')
def slots(b,h):
 o,v,p=O[h],V[h],P[h]
 events=sorted([(x['at'],'part')for x in o['owners']]+[(x['at'],'parameter')for x in v['parameters']]+[(x['at'],'link')for x in o['refs']]+[(x['at'],'helper')for x in p['properties']])
 idx=1;classes={};obj={}
 for a,k in events:
  tag=struct.unpack_from('<H',b,a)[0]
  if tag==65535:
   assert k not in classes
   classes[k]=idx;idx+=1
  else:assert tag==(0x8000|classes[k])
  obj[idx]=(a,k);idx+=1
 assert classes['link']==p['referenceClass'] and classes.get('helper')==p['helperClass']
 return classes,obj,o['refs']
def nextCfg(ref,a):return next((r['id']for r in ref if r['at']>a),None)
D=collections.Counter();rows=[];by=collections.Counter()
TAIL=struct.pack('<II',0,1)+bytes.fromhex('000000000000f0bf')
HELPER=bytes.fromhex('ffff00001300')+b'suOlePropertyHelper'
PAIR=bytes.fromhex('ffff01001800')+b'moParameterNameValuePair'
PART=bytes.fromhex('ffff01001400')+b'moPartConfigObject_c'
def helper_shape(b,a):
 if not b.startswith(HELPER,a):return False
 k=a+len(HELPER)
 try:z,t=string(b,k)
 except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):return False
 return b.startswith(bytes.fromhex('fffeff'),k)and bool(t)and z+16<=len(b)and struct.unpack_from('<I',b,z)[0]>0 and b[z+4:z+16]==struct.pack('<III',2,0,0x20000000)
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net' and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('CnfgObjs'));b=base64.b64decode(v);D['streams']+=1;by[c]+=1
 if p.mode=='original':
  classes,obj,ref=slots(b,h)
  params=sum(k=='parameter'for idx,(a,k)in obj.items()if idx<classes['link'])
  for a,z,nonempty in R.pop((h,i)):
   D['groups']+=1;previous=[x for x in V[h]['parameters']if x['stop']==a]
   assert len(previous)==1
   p0=previous[0];end,text=string(b,p0['nameAt'])
   assert bool(text)and end==p0['valueAt'] and end+24==a and b[end+8:a]==TAIL
   assert check(b,a+36)
   lead=b[a:a+36];mode=lead[24]
   assert len(lead)==36 and lead[:24]==bytes(24)and lead[25:]==bytes(11)and mode in (0,1)
   D['exactPriorParameterEnd']+=1;D['zeroMode']+=mode==0;D['oneMode']+=mode==1
   D['modeMatchesPartClass']+=mode==classes['part']
   count=(z-a-56)//14;w=struct.unpack_from('<H',b,a+54)[0]
   D['equalsFollowingPacketCount']+=w==count
   D['equalsInitialParameterCount']+=w==params;D['equalsInitialParameterCountPlusOne']+=w==params+1
   D['variantCountRelation']+=w==params+int(mode==1)
   D['earlierObjectSlot']+=w in obj and obj[w][0]<a
   D['sameScopeEarlierSlot']+=w in obj and obj[w][0]<a and nextCfg(ref,obj[w][0])==nextCfg(ref,a)
   D['literalClassIndex']+=w in classes.values()
   shifts=[d for d in(-4,-2,2,4)if b[a+d:a+d+24]==bytes(24) and b[a+d+25:a+d+36]==bytes(11)and check(b,a+d+36)]
   D['shiftTests']+=4;D['shifted']+=len(shifts)
   rows.append([h,c,i,a,z,p0['at'],p0['nameAt'],mode==1,w==params,w==params+1,w==count,w in obj and obj[w][0]<a,w in obj and obj[w][0]<a and nextCfg(ref,obj[w][0])==nextCfg(ref,a),nonempty])
 else:
  for m in re.finditer(re.escape(J),b):
   at=m.start();a=at-36;after=m.end()+2
   lead=b[a:at];assert check(b,at)
   D['strings']+=1;D['zeroLead']+=lead==bytes(36);D['oneLead']+=lead[:24]+lead[25:]==bytes(35)and lead[24:25]==b'\x01'
   D['rightLiteralHelper']+=helper_shape(b,after)
   D['packetShape']+=packet(b,after)
   prior=[]
   for k in range(max(2,a-300),a-24):
    if not b.startswith(bytes.fromhex('fffeff'),k):continue
    try:end,t=string(b,k)
    except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
    if end+24==a and t and b[end+8:end+24]==TAIL:prior.append(k)
   q=at-38-14;footer=b[at-38:at]
   hdr=struct.unpack_from('<IIIH',b,q)
   owner=(b.startswith(PART,2)and b[q-2:q]==b'\x01\x80')or b.startswith(PART,q-len(PART))
   footerShape=len(footer)==38 and footer[:24]==bytes(24)and footer[24]in(0,1)and footer[25:]==bytes(13)
   emptyOwner=owner and hdr[0]in(0,1) and 0<hdr[1]<65536 and hdr[2:]==(0,0) and footerShape
   D['priorParameterBoundary']+=bool(prior);D['standardEmptyOwnerFooter']+=emptyOwner
   shifts=[d for d in(-4,-2,2,4)if b[a+d:a+d+36]==bytes(36)and check(b,at+d)]
   D['shiftTests']+=4;D['shifted']+=len(shifts)
   rows.append([h,c,i,a,at,after,lead==bytes(36),helper_shape(b,after),bool(prior),emptyOwner])
assert proc.wait()==0
if p.mode=='original':assert not R
print(json.dumps(dict(counts=D,byCode=by,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
