"""Compare the bounded History footer with independently parsed document metadata."""
import sys,json,lzma,base64,subprocess,struct,collections
from hashlib import sha256
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP191'));from manager import string
mode=sys.argv[4];orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:docProps\\/core\\.xml|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/(?:^|\\/)History$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"






proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in orig])),mode],stdout=subprocess.PIPE)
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

C=collections.Counter();by=collections.Counter();matched=collections.Counter();rows=[];scopes=[];vals=[];shape=collections.Counter();exceptions=[];noTail=[]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if mode=='net'and h in orig:continue
 i,_,v=next(r for r in rr if r[1].rsplit('/',1)[-1]=='History');b=base64.b64decode(v)
 C['streams']+=1
 try:hr,left=history_roles(b,H)
 except (AssertionError,struct.error,IndexError,UnicodeError,ValueError):
  C['refused']+=1;continue
 C['listRead']+=1;by[left]+=1
 if left!=22:
  noTail.append([h,i,c,len(b),left,sha256(b).hexdigest()]);continue
 a=len(b)-left;tail=b[a:];vals.append(tail);C['firstFourZero']+=tail[:4]==bytes(4)
 if tail[:4]!=bytes(4):exceptions.append([h,i,c,len(b),a,a+4,'firstWordNonzero'])
 if tail[18]!=0:exceptions.append([h,i,c,len(b),a+18,a+19,'byte18Nonzero'])
 C['tail22']+=1
 core=[base64.b64decode(v)for i0,n,v in rr if n=='docProps/core.xml'];xml=collections.defaultdict(set)
 if len(core)==1:
  assert b'<!DOCTYPE'not in core[0].upper()
  try:root=ET.fromstring(core[0])
  except ET.ParseError:root=None
  if root is not None:
   C['coreFiles']+=1
   for e in root.iter():
    k=e.tag.rsplit('}',1)[-1]
    if k not in ('created','modified')or not e.text:continue
    try:xml[k].add(int(datetime.fromisoformat(e.text.replace('Z','+00:00')).timestamp()))
    except ValueError:continue
 source={'historyRelease':{v for v,t,created,d in H if v},'historyDay':{d for v,t,created,d in H if d},'historyTime':{int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())for v,t,created,d in H if t},'xmlCreated':xml['created'],'xmlModified':xml['modified']}
 for x in range(19):
  word=struct.unpack_from('<I',tail,x)[0];C['u32Tests']+=1
  for kind,ss in source.items():
   if word and word in ss:matched['u32',x,kind]+=1;rows.append([h,i,c,a,len(b),x,x+4,'u32',kind])
 for x in range(15):
  lo,hi=struct.unpack_from('<II',tail,x);C['filetimeTests']+=2
  for k,d in [('loFirst',(hi<<32)|lo),('hiFirst',(lo<<32)|hi)]:
   sec=d//10000000-11644473600
   for s,ss in source.items():
    if s in ('historyTime','xmlCreated','xmlModified')and sec in ss:
     if d!=0 and sec>=315532800:matched[k,x,s]+=1;rows.append([h,i,c,a,len(b),x,x+8,k,s])
     else:C['zeroOrImplausibleFiletimeMatches']+=1
 scopes.append([h,i,c,len(b),sha256(b).hexdigest(),a])
assert proc.wait()==0
print(json.dumps(dict(counts=C,byTailWidth=by,matched=[[k,x,s,n]for(k,x,s),n in sorted(matched.items())],zeroCounts=[sum(b[k]==0 for b in vals)for k in range(22)],distinctCounts=[len({b[k]for b in vals})for k in range(22)],rows=sorted(rows),scopes=sorted(scopes),exceptions=sorted(exceptions),noTail=sorted(noTail)),sort_keys=True,separators=(',',':')))
