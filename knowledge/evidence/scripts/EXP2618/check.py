"""Compare the legacy Header external-list lead and bounded metadata suffixes."""
import sys,json,lzma,base64,subprocess,struct,collections,hashlib,re
from hashlib import sha256
from datetime import datetime
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP210'));from header_logs import read,declare,count,string,EVENT,EPOCH
mode=sys.argv[4]
P=[base64.b64decode(x)for x in sys.argv[5:]] if len(sys.argv)>5 else [(S/f'EXP{n}/original.json.xz').read_bytes()for n in (2575,2576)]
assert [sha256(x).hexdigest()for x in P]==['694de2a34cc18354c42ed5cfe74b08547772f77b774d412db7dadb8e8c4ecaf6','be38585212414254859d29bd9fd20bcdef9d0faab9734acb4cd6a2734ad222de']
A,B=[json.loads(lzma.decompress(x))for x in P]
W={(r[0],r[2]):r for r in A['rows']};V={(r[0],r[2]):r for r in B['rows']}
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header|Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>net?/^(?:Contents\\/)?Header2$/i.test(x.name):/^(?:Contents\\/)?Header$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>x===mgr||/(?:^|\\/)History$/i.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h,i in W])),mode],stdout=subprocess.PIPE)
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def prefix(b,code):
    p=0;spans=[];tot=collections.Counter();stamps=[];strings=[]
    def mark(a,z,k):
        assert 0<=a<z<=len(b) and (not spans or spans[-1][1]==a)
        spans.append([a,z,'legacyHeader.'+k])
        return z
    def cls(a,k,schema=1):
        d=declare(k,schema)
        assert b.startswith(d,a)
        return mark(a,a+len(d),'literalClassDeclaration')
    def tag(a,n):
        assert u16(b,a)==0x8000+n
        return mark(a,a+2,'localClassTagLE16')
    def cnt(a,k):
        z,n=count(b,a)
        assert 0<=n<=len(b)
        return mark(a,z,k),n
    def counted(a,k):
        z,t=string(b,a)
        # Preserve the independently read counted extent, not the string contents.
        strings.append([a,z])
        return mark(a,z,k),t
    p=cls(p,'moHeader_c')
    if code>=15000:
        assert struct.unpack_from('<I',b,p)[0]==1
        p=mark(p,p+4,'headerWordUnknown')
    old=b.startswith(declare('CStringArray',0),p)
    p=cls(p,'CStringArray'if old else 'su_CStringArray',0)
    p,n=cnt(p,'stringCount')
    for _ in range(n):
        p,_=counted(p,'arrayCString')
    tot['firstArrayStrings']+=n
    p=tag(p,3)
    p,n=cnt(p,'stringCount')
    for _ in range(n):
        p,_=counted(p,'arrayCString')
    tot['secondArrayStrings']+=n
    p,n=cnt(cls(p,'suObList'),'logCount')
    assert n>0
    for j in range(n):
        p=cls(p,'moLogs_c')if j==0 else tag(p,8)
        p,nst=cnt(p,'stampCount')
        for k in range(nst):
            p=cls(p,'moStamp_c')if j==k==0 else tag(p,10)
            a=p
            ev,_,_,sec=struct.unpack_from('<HHHI',b,p)
            p=mark(p,p+2,'eventCode')
            p=mark(p,p+4,'stampWordsUnknown')
            p=mark(p,p+4,'stampSeconds')
            p,what=counted(p,'eventCString')
            assert EVENT.get(what,-1)==ev and EPOCH[0]<=sec<EPOCH[1]
            stamps.append([a,sec])
        p=mark(p,p+4,'logWordUnknown')
        p,_=counted(p,'logNameCString')
    tot['logs']=n;tot['stamps']=len(stamps)
    tot['oldArrayClass']=int(old)
    return p,spans,tot,stamps,strings
def unicodeFrame(b,a):
    if a+4>len(b)or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
    z=a+4+2*b[a+3]
    if z>len(b):return None
    try:r,t=string(b,a)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):return None
    return z if r==z and t else None

C=collections.Counter();forms=collections.Counter();listCounts=collections.Counter();rows=[];copyRows=[];timeRows=[];shift=collections.Counter();scopes=[];modernRows=[];netRefused=[]
L=declare('moExtObjectList_c');E=declare('moExtObject_c');D=declare('moObjFileDef_c')
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if mode=='net'and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('Header'if mode=='original'else'Header2'))
 b=base64.b64decode(v);C['streams']+=1
 try:end,spans,tot,stamps,strings=prefix(b,c)
 except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
  C['prefixRefused']+=1
  if mode=='net':netRefused.append([h,i,c,'prefix'])
  continue
 C['prefixRead']+=1
 if mode=='net':
  try:q,logEnd,logs,rs=read(b,c)
  except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):C['modernFullRefused']+=1;netRefused.append([h,i,c,'full']);continue
  if logEnd!=end:C['modernLogEndRefused']+=1;netRefused.append([h,i,c,'logEnd']);continue
  C['modernFullRead']+=1
  times=collections.defaultdict(set)
  for a,t in stamps:times[t].add('log')
  for v,t,created,day in H:
   if t:times[int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())].add('history')
  assert end+8<=len(b)
  C['modernFirstWordTests']+=1
  n=struct.unpack_from('<I',b,end)[0]
  if n and n in times:
   C['modernFirstWordMatch']+=1
   for k in times[n]:C['modernFirst'+k.capitalize()]+=1
   for d0 in(-4,-2,2,4):
    x=end+d0;C['modernFirstShiftTests']+=1
    vv=struct.unpack_from('<I',b,x)[0];shift['modernFirst']+=bool(vv and vv in times)
  form='direct';nc=None
  if b.startswith(L,end+8):
   a=end+8+len(L);z,k=count(b,a);form='list';nc=k
   assert b.startswith(E,z) and [a,z,'externalObjectCount']in rs
   C['listLead']+=1;listCounts[k]+=1;forms['list']+=1
   for d0 in(-4,-2,2,4):
    C['listShiftTests']+=1;shift['list']+=b.startswith(L,end+8+d0)
  elif b.startswith(E,end+14):C['directLead']+=1;forms['direct']+=1
  else:assert False
  modernRows.append([h,i,c,len(b),sha256(b).hexdigest(),end,form,nc,sorted(times.get(n,[]))if n else [],[[a+6,a+10]for a,t in stamps if t==n and n]])
  continue
 assert W.pop((h,i))==[h,c,i,len(b),sha256(b).hexdigest(),end,dict(tot),spans]
 current=V.get((h,i));fields=current[-1]if current else []
 assert not current or current[:6]==[h,c,i,len(b),sha256(b).hexdigest(),end]
 gaps=[];cur=end
 for a,z,k in fields:
  if cur<a:gaps.append([cur,a])
  cur=z
 if cur<len(b):gaps.append([cur,len(b)])
 C['gapBytes']+=sum(z-a for a,z in gaps);scopes.append([h,i,c,len(b),sha256(b).hexdigest(),end,gaps])
 if current and b.startswith(L,end+8):
  a=end+8+len(L);z,k=count(b,a);assert z==a+2 and k==1 and b.startswith(E,z)
  C['listLead']+=1;listCounts[k]+=1;forms['list']+=1
  for d0 in(-4,-2,2,4):
   C['listShiftTests']+=1;shift['list']+=b.startswith(L,end+8+d0)
  rows.append([h,i,c,len(b),sha256(b).hexdigest(),end,a,z,k,'list'])
 elif current and b.startswith(E,end+14):
  C['directLead']+=1;forms['direct']+=1;rows.append([h,i,c,len(b),sha256(b).hexdigest(),end,end+8,end+14,None,'direct'])
 else:forms['refused']+=1
 sources=collections.defaultdict(list)
 for a,z in strings:
  e,t=string(b,a)
  if t and e==z:sources[b[a:z]].append([a,z])
 times=collections.defaultdict(set);logPos=collections.defaultdict(list)
 for a,t in stamps:times[t].add('log');logPos[t].append([a+6,a+10])
 for v,t,created,day in H:
  if t:times[int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())].add('history')
 for a,z in gaps:
  for x in range(a,z-3):
   C['timeTests']+=1
   n=struct.unpack_from('<I',b,x)[0]
   if n and n in times:
    timeRows.append([h,i,c,a,z,x,x+4,sorted(times[n]),logPos.get(n,[])])
    C['timeMatch']+=1
    for dx in(-4,-2,2,4):
     y=x+dx
     if a<=y and y+4<=z:
      C['timeShiftTests']+=1;u=struct.unpack_from('<I',b,y)[0];shift['time']+=bool(u and u in times)
   if b[x:x+3]!=bytes.fromhex('fffeff'):continue
   q=unicodeFrame(b,x)
   if q is None or q>z:continue
   C['nonemptyString']+=1
   if b[x:q]in sources:
    C['exactStringCopy']+=1;copyRows.append([h,i,c,a,z,x,q,sources[b[x:q]]])
assert proc.wait()==0 and(mode=='net'or not W)
print(json.dumps(dict(counts=C,forms=forms,listCounts=listCounts,shifted=shift,rows=sorted(rows),scopes=sorted(scopes),timeRows=sorted(timeRows),copyRows=sorted(copyRows),modernRows=sorted(modernRows),netRefused=sorted(netRefused)),sort_keys=True,separators=(',',':')))
