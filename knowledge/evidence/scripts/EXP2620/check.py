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


def history_roles(b,H):
    p=0;roles=collections.defaultdict(list)
    def obj(a):
        t=struct.unpack_from('<H',b,a)[0]
        if t==65535:
            n=struct.unpack_from('<H',b,a+4)[0];q=a+6+n
            assert q<=len(b)
            return q
        assert t&0x8000;return a+2
    p=obj(p);count0=struct.unpack_from('<I',b,p)[0];p+=4
    assert count0==len(H)<=1000
    for idx,(version,time,created,day)in enumerate(H):
        a=p;w,u,sec=struct.unpack_from('<IHI',b,p);p+=10
        p,_=string(b,p);ver=struct.unpack_from('<I',b,p)[0];p+=4
        assert ver==version and sec==(int(datetime.fromisoformat(time.replace('Z','+00:00')).timestamp())if time else 0)
        p=obj(p);k=struct.unpack_from('<I',b,p)[0];p+=4;assert k<=100
        words=struct.unpack_from('<'+'I'*k,b,p) if k else ();p+=4*k
        assert (words[-1]&0xffffff if k else 0)==(day or 0)
        assert bool(k>0 and words[0]>>24==1)==bool(created)
        roles['rowU32'].append([w,a,a+4,idx]);roles['rowU16'].append([u,a+4,a+6,idx])
        roles['timeLow16'].append([sec&65535,a+6,a+10,idx])
        for j,v in enumerate(words):
            roles['dayLow16'].append([v&65535,p-4*k+4*j,p-4*k+4*j+4,idx])
    assert p<=len(b)
    for off in range(len(b)-p):
        if p+off+2<=len(b):roles['tailU16'].append([struct.unpack_from('<H',b,p+off)[0],p+off,p+off+2,off])
        if p+off+4<=len(b):roles['tailU32'].append([struct.unpack_from('<I',b,p+off)[0],p+off,p+off+4,off])
    return roles,len(b)-p
C=collections.Counter();by=collections.Counter();source=collections.Counter();rows=[];refused=[];shift=collections.Counter();second=collections.Counter();secondValues=collections.defaultdict(set);wordKinds=collections.Counter();secondRows=[];secondFile=collections.defaultdict(list);relations=collections.Counter();historyKinds=collections.Counter();historyRefused=0;tailOffsets=collections.Counter()
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if mode=='net'and h in orig:continue
 history={int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())for v,t,created,day in H if t}
 release={v for v,t,created,day in H if v};day={d for v,t,created,d in H if d}
 files={i:(n,base64.b64decode(v))for i,n,v in rr}
 hs=[b for n,b in files.values()if n.rsplit('/',1)[-1]=='History'];hr={}
 if len(hs)==1:
  try:hr,left=history_roles(hs[0],H);C['historyRoleFiles']+=1;C['historyTailWidth'+str(left)]+=1
  except (AssertionError,struct.error,IndexError,ValueError,UnicodeError):C['historyRoleRefused']+=1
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
  secondValues[kind,c].add(t);secondFile[h].append((kind,t,i,end,sha256(b).hexdigest(),len(b),b[end:end+12],b[end-4:end+8]))
  for k,v0 in [('allFF',0xffffffff),('one',1),('two',2),('three',3),('four',4),('firstWord',v),('logCount',tot['logs']),('stampCount',tot['stamps']),('firstArrayCount',tot['firstArrayStrings']),('secondArrayCount',tot['secondArrayStrings'])]:
   wordKinds[kind,k]+=t==v0
  logIds={struct.unpack_from('<I',b,x)[0]for x,y,k in spans if k=='legacyHeader.logWordUnknown'and y-x==4}
  wordKinds[kind,'logWord']+=t in logIds
  firstStamp={struct.unpack_from('<H',b,x)[0]for x,y,k in spans if k=='legacyHeader.stampWordsUnknown'and y-x==4}
  secondStamp={struct.unpack_from('<H',b,x+2)[0]for x,y,k in spans if k=='legacyHeader.stampWordsUnknown'and y-x==4}
  wordKinds[kind,'firstStampUnknownU16']+=t in firstStamp;wordKinds[kind,'secondStampUnknownU16']+=t in secondStamp
  wordKinds[kind,'low16One']+=(t&0xffff)==1
  wordKinds[kind,'high16Zero']+=(t>>16)==0
  wordKinds[kind,'high16FF']+=(t>>16)==0xffff
  if hr:
   C[kind+'HistoryRoleTests']+=1
   for k,vec in hr.items():
    historyKinds[kind,k]+=any(t==v0 for v0,*_ in vec)
    if k.startswith('tail'):
     for v0,a0,z0,offset in vec:
      if t==v0:tailOffsets[kind,k,offset]+=1
  rows.append([h,i,c,kind,len(b),sha256(b).hexdigest(),end,W,logPos.get(v,[]),bool(t==0)])
assert proc.wait()==0
copies=[];relationsShift=collections.Counter()
for h,R in secondFile.items():
 head=[r for r in R if r[0]=='Header2'];model=[r for r in R if r[0]=='ModelHeader']
 if len(head)==1:
  _,t,i,a,hs,n,tail,pre=head[0]
  for _,u,j,z,hs0,n0,tail0,pre0 in model:
   relations['numberedComparisons']+=1
   same=t==u;relations['sameHeaderWord']+=same
   eq=hs==hs0 and n==n0;relations['sameCompleteStreamDigest']+=eq
   if same:
    relations['sameWordDifferentStream']+=not eq
    for dx in(-4,-2,2,4):
     v0=tail0[4+dx:8+dx]
     assert len(v0)==4
     relations['shiftTests']+=1;relationsShift[dx]+=int.from_bytes(v0,'little')==t
   copies.append([h,i,j,a+4,z+4,hs,hs0,n,n0,same,eq])
print(json.dumps(dict(counts=C,byCode=[[k,c,n]for(k,c),n in sorted(by.items())],sources=[[k,s,n]for(k,s),n in sorted(source.items())],shifted=shift,second=[[k,s,n]for(k,s),n in sorted(second.items())],rows=sorted(rows),refused=sorted(refused),secondDistinct=[[k,c,len(v)]for(k,c),v in sorted(secondValues.items())],wordKinds=[[k,s,n]for(k,s),n in sorted(wordKinds.items())],sameFile=relations,historyKinds=[[k,s,n]for(k,s),n in sorted(historyKinds.items())],tailOffsets=[[k,s,o,n]for(k,s,o),n in sorted(tailOffsets.items())],copies=sorted(copies),copyShift=relationsShift),sort_keys=True,separators=(',',':')))
