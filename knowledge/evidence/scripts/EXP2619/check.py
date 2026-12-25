"""Corroborate post-log timestamp words using only header and document metadata."""
import sys,json,lzma,base64,subprocess,struct,collections
from hashlib import sha256
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP210'));from header_logs import read,declare,count,string,EVENT,EPOCH
mode=sys.argv[4];orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|Config-\\d+-ModelHeader)|docProps\\/core\\.xml|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?(?:Header2|Config-\\d+-ModelHeader)$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"





proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in orig])),mode],stdout=subprocess.PIPE)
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


C=collections.Counter();by=collections.Counter();source=collections.Counter();rows=[];refused=[];shift=collections.Counter();second=collections.Counter()
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if mode=='net'and h in orig:continue
 history={int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())for v,t,created,day in H if t}
 release={v for v,t,created,day in H if v};day={d for v,t,created,d in H if d}
 files={i:(n,base64.b64decode(v))for i,n,v in rr}
 core=[b for n,b in files.values()if n=='docProps/core.xml'];xml=collections.defaultdict(set)
 if len(core)==1:
  assert b'<!DOCTYPE'not in core[0].upper()
  try:root=ET.fromstring(core[0])
  except ET.ParseError:root=None
  if root is not None:
   C['coreFiles']+=1
   for el in root.iter():
    k=el.tag.rsplit('}',1)[-1]
    if k not in ('created','modified')or not el.text:continue
    try:xml[k].add(int(datetime.fromisoformat(el.text.replace('Z','+00:00')).timestamp()))
    except ValueError:continue
 for i,(name,b)in files.items():
  stem=name.rsplit('/',1)[-1]
  if stem=='Header2':kind='Header2'
  elif stem.startswith('Config-')and stem.endswith('-ModelHeader'):kind='ModelHeader'
  else:continue
  C[kind+'Streams']+=1
  try:end,spans,tot,stamps,strings=prefix(b,c)
  except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):refused.append([h,i,c,kind,'prefix']);continue
  try:q,end2,logs,rs=read(b,c)
  except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):refused.append([h,i,c,kind,'full']);continue
  if end2!=end:refused.append([h,i,c,kind,'logEnd']);continue
  assert end+8<=len(b) and [end,end+8,'afterLogWordsUnknown']in rs
  C[kind+'Read']+=1;by[kind,c]+=1
  logPos=collections.defaultdict(list)
  for a,t in stamps:logPos[t].append([a+6,a+10])
  sources={'history':history,'log':set(logPos),'xmlCreated':xml['created'],'xmlModified':xml['modified']}
  v=struct.unpack_from('<I',b,end)[0];W=sorted(k for k,ss in sources.items()if v and v in ss)
  if W:
   C[kind+'FirstMatch']+=1
   for k in W:source[kind,k]+=1
   for dx in(-4,-2,2,4):
    C[kind+'ShiftTests']+=1
    vv=struct.unpack_from('<I',b,end+dx)[0]
    shift[kind]+=bool(vv and any(vv in ss for ss in sources.values()))
  t=struct.unpack_from('<I',b,end+4)[0]
  for k,ss in {**sources,'release':release,'day':day}.items():second[kind,k]+=bool(t and t in ss)
  C[kind+'SecondTests']+=1
  rows.append([h,i,c,kind,len(b),sha256(b).hexdigest(),end,W,logPos.get(v,[]),bool(t==0)])
assert proc.wait()==0
print(json.dumps(dict(counts=C,byCode=[[k,c,n]for(k,c),n in sorted(by.items())],sources=[[k,s,n]for(k,s),n in sorted(source.items())],shifted=shift,second=[[k,s,n]for(k,s),n in sorted(second.items())],rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
