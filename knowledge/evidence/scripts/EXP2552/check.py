import argparse,base64,collections,gzip,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
OR={(h,i):(c,x,a,z,end)for h,i,j,c,x,a,z,end in json.loads(gzip.decompress((S/'EXP374/ranges.json.gz').read_bytes()))if j is None}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:(?:Contents|ThirdPtyStore)\\/)?(?:VisualStates)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:ThirdPtyStore\\/)?VisualStates$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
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
 return kr,nr,8+len(KEY)+w,at,a,z,z+4,sr,start
PROPS=literal('moVisualProperties_c')
FACE=literal('moCompFace_c');SOLID=literal('moCompSolidBody_c')
TERM=struct.pack('<3I',1,1,2);CHILD=struct.pack('<5I',1,0,6,1,0)
F=collections.defaultdict(dict)
for d,i,j,c,k,state,tag,x,b0,p0,end,form,known in json.loads(lzma.decompress((S/'EXP546/original-ranges.json.xz').read_bytes())):
 if j is None:F[d,i][tag]=(x,end,form)
def W(b,p):return struct.unpack_from('<H',b,p)[0]
def tag(b,p,v):return 0<=p and p+2<=len(b)and W(b,p)==0x8000|v
def comp(b,p,w):
 a=p+2+w
 return tag(b,p,5) and a+20<=len(b)and b[p+2:p+37]==bytes(35)and(w==43 or b[p+45:p+61]==bytes([255])*16)and b[a+8:a+20]==TERM
def declarations(b,end):
 found=[]
 for m in re.finditer(b'\xff\xff[\x00\x01]\x00',b[:end]):
  a=m.start();n=W(b,a+4)if a+6<=end else 0
  if 1<=n<=80 and a+6+n<=end and re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]*',b[a+6:a+6+n]):found.append((a,b[a:a+6+n]))
 return found
def root_slots(b,end,start):
 found=declarations(b,end)
 if len(found)!=6 or [v for _,v in found]!=[KEY,HOLDER,UNIT,ATTR,PROPS,STATE]or found[0][0]!=8 or found[4][0]!=start:return
 return found[3][0],found[5][0]
def generic_prefix(b,a):
 p=a+12
 if p+4>len(b)or not b.startswith(bytes.fromhex('fffeff'),p):return
 try:first,_=string(b,p)
 except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):return
 if not b.startswith(bytes.fromhex('fffeff'),first):return
 try:second,_=string(b,first)
 except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):return
 if second+32>len(b)or b[second:second+8]!=bytes.fromhex('000000000000f03f'):return
 return p,first,second
def replay(b,c,end,start,expected=None,shift=0,slotShift=0):
 loc=root_slots(b,end,start)
 if loc is None:return [],{},'rootClasses'
 prior=end+shift
 if not b.startswith(FEATURE,prior):return [],{},'firstLiteral'
 last=13+slotShift;props={8+slotShift:loc[0]};states={12+slotShift:loc[1]}
 q=prior+len(FEATURE);width=WIDTH[c]-12;out=[];cnt=collections.Counter();finished=0
 def cshape(p):
  a=p+2+width
  return tag(b,p,5+slotShift)and a+20<=len(b)and b[p+2:p+37]==bytes(35)and(width==43 or b[p+45:p+61]==bytes([255])*16)and b[a+8:a+20]==TERM
 while q+2+width+20<=len(b)and cshape(q):
  bodyEnd=q+2+width+20;cnt['bodyFrames']+=1
  if expected is not None and expected.get(prior)!=(q,bodyEnd,'literal'if finished==0 else 'short'):return out,cnt,'priorEvidence'
  cursor=bodyEnd;spans=[];extra=0;newProp=False;newState=False;pt=None;st=None;ct=collections.Counter()
  if tag(b,cursor,7+slotShift)and cursor+8<=len(b)and b[cursor+2:cursor+8]==struct.pack('<IH',1,0):
   spans.append([cursor,cursor+2,'shortPropertyAttributeClass'])
   spans.append([cursor+2,cursor+6,'propertyAttributeCount'])
   spans.append([cursor+6,cursor+8,'nullPropertyReference'])
   assert last+3 not in props and last+3 not in states
   props[last+3]=cursor;cursor+=8;extra+=1;newProp=True
  elif cursor+2<=len(b)and W(b,cursor)in props:
   value=W(b,cursor);pt=props[value];assert pt<cursor and value not in states
   ct['rootPropertyReferences']+=pt==loc[0]
   ct['propertyReferences']+=1
   ct['propertyWrongTypeMatches']+=value in states
   for d in (-4,-2,2,4):
    if 0<=cursor+d and cursor+d+2<=len(b):ct['shiftedPropertyRefTests']+=1;ct['shiftedPropertyRefMatches']+=W(b,cursor+d)in props
   spans.append([cursor,cursor+2,'propertyAttributeObjectReference'])
   cursor+=2
  elif tag(b,cursor,7+slotShift) and cursor+8<=len(b)and b[cursor+2:cursor+6]==struct.pack('<I',1)and tag(b,cursor+6,9+slotShift):
   raw=cursor+8;prefix=generic_prefix(b,raw)
   if prefix is None:return out,cnt,'propertyPrefixRefused'
   spans=[[cursor,cursor+2,'shortPropertyAttributeClass'],[cursor+2,cursor+6,'propertyAttributeCount'],[cursor+6,cursor+8,'shortVisualPropertyClass']]
   out.append([cursor,raw,spans,prefix])
   return out,cnt,'inlinePropertyHeader'
  else:return out,cnt,'property'
  if tag(b,cursor,11+slotShift)and cursor+22<=len(b)and b[cursor+2:cursor+22]==CHILD:
   spans.append([cursor,cursor+2,'shortStateAttributeClass'])
   spans.append([cursor+2,cursor+6,'stateAttributeCount'])
   spans.append([cursor+6,cursor+22,'stateAttributeWordsUnknown'])
   assert last+3+extra not in props and last+3+extra not in states
   states[last+3+extra]=cursor;cursor+=22;extra+=1;newState=True
  elif cursor+2<=len(b)and W(b,cursor)in states:
   value=W(b,cursor);st=states[value];assert st<cursor and value not in props
   ct['rootStateReferences']+=st==loc[1]
   ct['stateReferences']+=1
   ct['stateWrongTypeMatches']+=value in props
   for d in (-4,-2,2,4):
    if 0<=cursor+d and cursor+d+2<=len(b):ct['shiftedStateRefTests']+=1;ct['shiftedStateRefMatches']+=W(b,cursor+d)in states
   spans.append([cursor,cursor+2,'stateAttributeObjectReference'])
   cursor+=2
  else:return out,cnt,'state'
  if not tag(b,cursor,13+slotShift)or not cshape(cursor+2):return out,cnt,'followingFeatureMissing'
  if expected is not None and expected.get(cursor)!=(cursor+2,cursor+4+width+20,'short'):return out,cnt,'followingEvidence'
  assert all(x[1]==y[0]for x,y in zip(spans,spans[1:]))and spans[0][0]==bodyEnd and spans[-1][1]==cursor
  cnt['exactAdjacent']+=1;cnt['newProp']+=newProp;cnt['newState']+=newState;cnt.update(ct)
  out.append([bodyEnd,cursor,spans,pt,st,newProp,newState])
  last+=2+extra;prior=cursor;q=cursor+2;finished+=1
 return out,cnt,'bodyFrame'
APP={(h,i,start):(p,first,second)for h,i,c,start,p,first,second,t,*_ in json.loads(gzip.decompress((S/'EXP327/ranges.json.gz').read_bytes()))}
C=collections.Counter();by=collections.Counter();rows=[];stops=collections.Counter();controls=collections.Counter()
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('VisualStates'));b=base64.b64decode(v);C['streams']+=1
 try:r=read(b,c)
 except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):continue
 if not r:continue
 _,_,_,at,a,z,end,sr,start=r
 if p.mode=='original':assert OR.pop((h,i))==(c,at,a,z,end)
 if not b.startswith(PROPS,start)or not b.startswith(FEATURE,end)or len(sr)!=1:continue
 C['rootFeature']+=1
 if root_slots(b,end,start)is None:stops['rootClasses']+=1;continue
 C['exactSixLiteralClasses']+=1
 expected=F[h[:8],i]if p.mode=='original'else None
 rr,ct,stop=replay(b,c,end,start,expected=expected)
 stops[stop]+=1
 if stop!='inlinePropertyHeader':continue
 lo,hi,sp,prefix=rr[-1];assert hi-lo==8
 if p.mode=='original':
  expected=APP.get((h,i,hi));C['matchedPriorAppearance']+=expected==prefix
  if expected!=prefix:C['unmatchedPriorAppearance']+=1;continue
 C['headers']+=1;by[c]+=1;rows.append([h,c,i,lo,hi,sp,prefix,len(rr)-1])
 for d in(-4,-2,2,4):
  controls['startTests']+=1;controls['startMatches']+=replay(b,c,end,start,shift=d)[2]=='inlinePropertyHeader'
  controls['prefixTests']+=1;controls['prefixMatches']+=generic_prefix(b,hi+d)is not None
 for d in(-2,-1,1,2):
  controls['slotTests']+=1;controls['slotMatches']+=replay(b,c,end,start,slotShift=d)[2]=='inlinePropertyHeader'
assert proc.wait()==0
if p.mode=='original':assert not OR
print(json.dumps(dict(counts=C,byCode=by,stops=stops,controls=controls,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
