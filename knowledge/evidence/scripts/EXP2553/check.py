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
   out.append([cursor,raw,spans,prefix,states.copy()])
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
AW={6000:36,7000:36,8000:36,9000:36,10000:40,11000:44,12000:44,13000:44,14000:152,15000:156,16000:156,17000:160,18000:160}
def tail_shape(b,x,stop,code):
 if not 0<=x<stop<=len(b):return False
 def expect(a,empty=False):
  if not b.startswith(bytes.fromhex('fffeff'),a):raise ValueError
  z,t=string(b,a)
  if z>stop or empty and t:raise ValueError
  return z
 try:
  if code<=13000:
   if stop-x!=AW[code]or b[x+32:x+36]!=bytes([255])*4:return False
   for q in (8,20):expect(x+q,True)
  elif code<=18000:
   if stop-x!=AW[code]:return False
   inc=0 if code==14000 else 4
   if b[x+140+inc:x+144+inc]!=bytes([255])*4:return False
   for q in (4,8,12,108,116+inc,128+inc):expect(x+q,True)
  else:
   if b[x+40:x+44]!=bytes([255])*4:return False
   for q in (4,16,28):expect(x+q,True)
   u=x+248
   for _ in range(5):u=expect(u)
   u=expect(u+4);u=expect(u,True);u=expect(u+28,True);u=expect(u,True);u=expect(u+8,True);u=expect(u,True);u=expect(u,True)
   if u!=stop:return False
 except (AssertionError,ValueError,IndexError,UnicodeError,struct.error,KeyError):return False
 return True
APP={(h,i,start):(p,first,second,offs[-1])for h,i,c,start,p,first,second,t,offs,*_ in json.loads(gzip.decompress((S/'EXP327/ranges.json.gz').read_bytes()))}
FN=collections.defaultdict(dict)
for d,i,j,c,k,state,tag0,x,b0,p0,end,form,known in json.loads(lzma.decompress((S/'EXP546/sldprt-net-ranges.json.xz').read_bytes())):
 if j is None:FN[d,i][tag0]=(x,end,form)
def generic_body_end(b,raw,stop):
 head=generic_prefix(b,raw)
 if head is None:return
 last=head[2]+32
 if last+36>stop:return
 def read(a):
  if not b.startswith(bytes.fromhex('fffeff'),a):raise ValueError
  z,_=string(b,a)
  if z>stop:raise ValueError
  return z
 try:
  mode=U(b,last+16);base=last+40
  if mode==1:
   if b[last+20:last+28]!=b[last+28:last+36]or int.from_bytes(b[last+20:last+28],'little')>>52&2047==2047:return
   base=read(last+124)+42
   if b[base:base+4]==struct.pack('<I',1):base+=4
  e=read(base);nameEnd=read(e+16);textureEnd=read(nameEnd+81);detailEnd=read(textureEnd+12)
  at=detailEnd+68
  if at+12>stop or b[at-8:at]!=struct.pack('<2f',90,1):return
  if b[at:at+4]!=b[at+4:at+8]or int.from_bytes(b[at:at+4],'little')>>23&255==255:return
  return read(at+8)
 except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):return
def resumed(b,c,end,start,expected,appRows,mode):
 loc=root_slots(b,end,start)
 if loc is None or not b.startswith(FEATURE,end):return [],[],{},'root'
 rootRaw=start+len(PROPS);rootStop=end-20-len(STATE)
 rootEnd=generic_body_end(b,rootRaw,rootStop)
 if rootEnd is None or not tail_shape(b,rootEnd,rootStop,c):return [],[],{},'rootProperty'
 width=WIDTH[c]-12;last=13;props={8:loc[0]};states={12:loc[1]};inlineSources=set();newRefs=collections.Counter();rows=[];inline=[];cnt=collections.Counter()
 q=end+len(FEATURE);prior=end
 while q+2+width+20<=len(b)and comp(b,q,width):
  bodyEnd=q+2+width+20
  if expected.get(prior)!=(q,bodyEnd,'literal'if prior==end else 'short'):return rows,inline,cnt,'priorEvidence'
  cursor=bodyEnd;extra=0;spans=[];pt=None;st=None;newProp=False;newState=False;ct=collections.Counter()
  if tag(b,cursor,7) and cursor+8<=len(b)and b[cursor+2:cursor+8]==struct.pack('<IH',1,0):
   spans=[[cursor,cursor+2,'shortPropertyAttributeClass'],[cursor+2,cursor+6,'propertyAttributeCount'],[cursor+6,cursor+8,'nullPropertyReference']]
   props[last+3]=cursor;cursor+=8;extra+=1;newProp=True
  elif cursor+2<=len(b)and W(b,cursor)in props:
   pt=props[W(b,cursor)]
   assert pt<cursor and W(b,cursor)not in states
   for d in(-4,-2,2,4):
    if 0<=cursor+d and cursor+d+2<=len(b):ct['shiftedPropertyRefTests']+=1;ct['shiftedPropertyRefMatches']+=W(b,cursor+d)in props
   spans=[[cursor,cursor+2,'propertyAttributeObjectReference']];cursor+=2
  elif tag(b,cursor,7)and cursor+8<=len(b)and b[cursor+2:cursor+6]==struct.pack('<I',1)and tag(b,cursor+6,9):
   raw=cursor+8
   nxt=sorted(k for k in expected if k>raw)
   if not nxt:return rows,inline,cnt,'noFollowingInline'
   following=nxt[0]
   if expected[following]!=(following+2,following+4+width+20,'short')or not tag(b,following,13)or not comp(b,following+2,width):return rows,inline,cnt,'followingInline'
   stop=following-2
   if W(b,stop)not in states:return rows,inline,cnt,'inlineStateRef'
   target=states[W(b,stop)];assert target<stop
   e=generic_body_end(b,raw,stop)
   if e is None or not tail_shape(b,e,stop,c):return rows,inline,cnt,'inlineBody'
   if mode=='original' and appRows.get(raw)!=e:return rows,inline,cnt,'inlineEvidence'
   # The property object is the bounded scalar-and-string serialization, not another archive object list.
   if declarations(b[raw:stop],stop-raw):return rows,inline,cnt,'extraLiteral'
   shifts=sum((v:=generic_body_end(b,raw+d,stop))is not None and tail_shape(b,v,stop,c)for d in(-4,-2,2,4))
   cnt['inlineShiftTests']+=4;cnt['inlineShiftMatches']+=shifts
   for d in(-4,-2,2,4):
    cnt['inlineStateShiftTests']+=1;cnt['inlineStateShiftMatches']+=0<=stop+d and stop+d+2<=len(b)and W(b,stop+d)in states
   cnt['inlineRootTailCopies']+=b[rootEnd:rootStop]==b[e:stop]
   slot=last+3;assert slot not in props and slot not in states and slot+1 not in props and slot+1 not in states
   props[slot]=cursor;inlineSources.add(cursor)
   inline.append([cursor,raw,e,stop,following,target,b[rootEnd:rootStop]==b[e:stop],slot])
   last+=4;prior=following;q=following+2
   continue
  else:return rows,inline,cnt,'property'
  if tag(b,cursor,11)and cursor+22<=len(b)and b[cursor+2:cursor+22]==CHILD:
   spans.extend([[cursor,cursor+2,'shortStateAttributeClass'],[cursor+2,cursor+6,'stateAttributeCount'],[cursor+6,cursor+22,'stateAttributeWordsUnknown']])
   states[last+3+extra]=cursor;cursor+=22;extra+=1;newState=True
  elif cursor+2<=len(b)and W(b,cursor)in states:
   st=states[W(b,cursor)];assert st<cursor and W(b,cursor)not in props
   for d in(-4,-2,2,4):
    if 0<=cursor+d and cursor+d+2<=len(b):ct['shiftedStateRefTests']+=1;ct['shiftedStateRefMatches']+=W(b,cursor+d)in states
   spans.append([cursor,cursor+2,'stateAttributeObjectReference']);cursor+=2
  else:return rows,inline,cnt,'state'
  if tag(b,cursor,13)and comp(b,cursor+2,width)and expected.get(cursor)==(cursor+2,cursor+4+width+20,'short'):
   kind='adjacent'
  elif cursor+8==len(b)and b[cursor:]==bytes(8):spans.append([cursor,cursor+8,'terminalZeroWordsUnknown']);cursor+=8;kind='terminal'
  elif b.startswith(FACE,cursor):kind='literalBoundary'
  else:return rows,inline,cnt,'following'
  if inline:
   cnt['newGaps']+=1;cnt.update(ct);cnt['newPropertyCount']+=newProp;cnt['newStateCount']+=newState
   if pt in inlineSources:cnt['inlinePropertyReferences']+=1;newRefs[pt]+=1
   rows.append([bodyEnd,cursor,spans,pt,st,newProp,newState,kind])
  last+=2+extra
  if kind!='adjacent':return rows,inline,cnt,kind
  prior=cursor;q=cursor+2
 return rows,inline,cnt,'body'
C=collections.Counter();rows=[];inlineRows=[];stops=collections.Counter();by=collections.Counter();types=collections.Counter();examples=[];seenPrefix=set()
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net'and h in orig:continue
 assert h[:8]not in seenPrefix;seenPrefix.add(h[:8])
 i,n,v=next(r for r in rr if r[1].endswith('VisualStates'));b=base64.b64decode(v);C['streams']+=1
 try:r=read(b,c)
 except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):continue
 if not r:continue
 _,_,_,at,a,z,end,sr,start=r
 if p.mode=='original':assert OR.pop((h,i))==(c,at,a,z,end)
 if not b.startswith(PROPS,start)or not b.startswith(FEATURE,end)or len(sr)!=1:continue
 expected=F[h[:8],i]if p.mode=='original'else FN[h[:8],i]
 old=[(p0,end0)for p0,(x,end0,k0)in expected.items()]
 appRows={a:v[3]for (hh,ii,a),v in APP.items()if hh==h and ii==i}
 if not root_slots(b,end,start):continue
 out,inline,ct,stop=resumed(b,c,end,start,expected,appRows,p.mode)
 if inline:
  C['inlineStreams']+=1;C['inlineHeaders']+=len(inline);C.update(ct);stops[stop]+=1;by[c]+=len(out)
  C['streamsWithInlineReference']+=ct.get('inlinePropertyReferences',0)>0
  for x in inline:inlineRows.append([h,c,i,*x])
  for x in out:rows.append([h,c,i,*x]);types[x[-1]]+=1
  examples.append([h,len(inline),len(out),ct.get('inlinePropertyReferences',0),stop])
 else:stops['noInline:'+stop]+=1
assert proc.wait()==0
if p.mode=='original':assert not OR
print(json.dumps(dict(counts=C,stops=stops,examples=sorted(examples),byCode=by,gapKinds=types,inlineRows=sorted(inlineRows),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
