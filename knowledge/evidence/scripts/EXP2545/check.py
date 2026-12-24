import argparse,base64,collections,gzip,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string,headers
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
OR={(h,i):(c,x,a,z,end)for h,i,j,c,x,a,z,end in json.loads(gzip.decompress((S/'EXP374/ranges.json.gz').read_bytes()))if j is None}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:(?:Contents|ThirdPtyStore)\\/)?(?:VisualStates|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:ThirdPtyStore\\/)?VisualStates$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in OR])),p.mode],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode()
KEY=literal('visStateKeyData_c');HOLDER=literal('moCompHolder_c');FEATURE=literal('moCompFeature_c')
UNIT=literal('moUnitComponent_c');ATTR=literal('visStateVisualPropertiesAttribute_c');STATE=literal('visStateVisualStateAttribute_c')
WIDTH={4400:59,4700:55,6000:55,7000:55,8000:55,9000:55,10000:55,11000:79,12000:87,13000:91,14000:91,15000:91,16000:91,17000:95,18000:95,19000:95}
def U(b,q):return struct.unpack_from('<I',b,q)[0]
def read(b,c):
 if len(b)<8 or c not in WIDTH or not b.startswith(KEY,8)or U(b,0)!=c:return
 a=8+len(KEY);w=8 if c==4400 else 12
 first=U(b,a);mode=0 if c==4400 else U(b,a+4);n=U(b,a+w-4)
 p0=a+w;q=p0+12*n
 if first not in((0,)if c==4400 else (5,0xffffffff))or mode not in(0,1)or not n or q+4>len(b):return
 kr=list(struct.iter_unpack('<3I',b[p0:q]))
 if len({r[0]for r in kr})!=n or any(r[2]!=1 for r in kr):return
 width=8 if c<=7000 else 12;footer=4 if c<=4700 else 8
 n=U(b,q);a=q+4;nr=[]
 if not n or n>(len(b)-a)//(8+width):return
 for _ in range(n):
  if not b.startswith(bytes.fromhex('fffeff'),a+4):return
  z,t=string(b,a+4)
  if z+width>len(b)or not t:return
  key=U(b,a);owner,word=struct.unpack_from('<2I',b,z)
  if word or(width==12 and U(b,z+8)not in(0,1)):return
  nr.append([a,key,t,owner]);a=z+width
 x=a+footer;tag=FEATURE if c==4400 else HOLDER
 if not b.startswith(tag,x)or not U(b,a+footer-4):return
 if footer==8 and U(b,a)!=0:return
 k=x+len(tag);a=k+len(UNIT);q=a+WIDTH[c];p0=q+len(ATTR);start=p0+4
 if not b.startswith(UNIT,k)or not b.startswith(ATTR,q)or b[a:a+35]!=bytes(35)or U(b,p0)!=1:return
 if c>=11000 and b[a+43:a+59]!=bytes([255])*16:return
 x=b.find(STATE,start)
 if x<0:return
 at=x+len(STATE);n=U(b,at);a=at+4;z=a+12*n
 if not n or z+4>len(b)or b[z:z+4]!=bytes(4):return
 sr=list(struct.iter_unpack('<3I',b[a:z]))
 if not all(r[2]==1 and r[1]==6 for r in sr):return
 return kr,nr,8+len(KEY)+w,at,a,z,z+4,sr
C=collections.Counter();by=collections.Counter();root=collections.Counter();nameRole=collections.Counter();exceptions=[];rows=[]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('VisualStates'));b=base64.b64decode(v);C['streams']+=1
 try:r=read(b,c)
 except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):continue
 if not r:continue
 kr,nr,keyStart,at,a,z,end,sr=r
 if p.mode=='original':
  target=OR.pop((h,i),None)
  if target is None:C['directUnindexed']+=1
  else:assert target==(c,at,a,z,end)
 C['checked']+=1;by[c]+=1;C['nameTablesUniqueIds']+=len({r[1]for r in nr})==len(nr);C['keyRows']+=len(kr);C['keySecondNames']+=sum(r[1] in {x[1]for x in nr}for r in kr)
 kh={r[0]:r[1]for r in kr};nk={r[1]for r in nr};linked={r[1]for r in kr}
 cm=[base64.b64decode(v)for _,n,v in rr if n.endswith('CMgrHdr2')]
 try:cfg={r0[4]:r0[6]for r0 in headers(cm[0],c)[0]}if len(cm)==1 else {}
 except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):cfg={}
 for j,key,name,owner in nr:
  C['nameRows']+=1;nameRole['comparable']+=bool(cfg);nameRole['ownerInConfig']+=owner in cfg;nameRole['nameEqualsConfigName']+=name in set(cfg.values());nameRole['sameOwnerName']+=cfg.get(owner)==name
 for v,x,y in sr:
  root['rows']+=1;root['nameId']+=v in nk;root['orderedKey']+=v in kh;root['orderedKeyLinkedName']+=v in kh and kh[v]in nk;root['nameAndKey']+=v in nk and v in kh
  root['configId']+=v in cfg;root['nameOnly']+=v in nk and v not in kh
  root['keyOnly']+=v in kh and v not in nk
  root['nameIdInKeySecond']+=v in linked
  root['rootNamesUnique']+=sum(v==r[1] for r in nr)==1
  root['unnamedFirstIsOne']+=v not in nk and v==1
  root['namedFirstIsOne']+=v in nk and v==1
  rowAt=a+12*sr.index((v,x,y));assert len(sr)==1
  rowNames=[j for j,key,_,_ in nr if key==v]
  keySeconds=[keyStart+12*k+4 for k,rr0 in enumerate(kr) if rr0[1]==v]
  keyFirsts=[keyStart+12*k for k,rr0 in enumerate(kr) if rr0[0]==v]
  shifts=[d for d in (-4,-2,2,4) if U(b,rowAt+d) in nk]
  root['shiftedWordReads']+=4;root['shiftedNameMatches']+=len(shifts)
  rows.append([h,c,i,rowAt,rowNames,len(keySeconds),keySeconds[:1],keyFirsts,shifts,v in cfg,v==1])
  if v not in nk:exceptions.append([h,c,i,rowAt,v==1,bool(rowNames),bool(keySeconds),bool(keyFirsts),v in cfg,len(kr),len(nr)])
assert proc.wait()==0
if p.mode=='original':assert not OR
print(json.dumps(dict(counts=C,byCode=by,root=root,owner=nameRole,exceptions=sorted(exceptions),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
