"""Find exact named metadata string copies within the checked clock-tail fences."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys,re
from datetime import datetime
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers,string
BAD=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)
raw=(S/'EXP2076/proof.json').read_bytes()
assert sha256(raw).hexdigest()=='baa954fa9e4f82203e7ee4a9b3cddd9ccb8e94e0d808976f956c1b9c17d3cee4'
W=collections.defaultdict(list)
for g,h,i,c,a,z,first,_,_,shifts in json.loads(raw)['rows']:
 if g==p.mode:
  assert a+144==first and first+8<z and not shifts
  W[h].append([i,c,first+8,z])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();rows=[];refused=[];shift=collections.Counter();timeOffsets=collections.Counter();timeRows=[];copyScopes=set();copyFiles=set()
wide=bytes.fromhex('fffeff')
for l in proc.stdout:
 h,c,rr,H=json.loads(l);C['files']+=1;d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr};i,b=d['CMgr']
 mh,hb=d['CMgrHdr2'];nodes=manager(b);hd,_=headers(hb,c);order=[r[0]for r in nodes]
 for ii,cc,a,z in W.pop(h):
  assert(i,c)==(ii,cc)and b[a-8:a]==(wide+bytes(1))*2 and z in order
  j=order.index(z);assert j>0
  prev,next0=nodes[j-1],nodes[j]
  assert prev[0]<a<z
  cid=prev[3];own=[r for r in hd if r[4]==cid and r[6]==prev[4]]
  assert len(own)==1
  C['windows']+=1;C['windowBytes']+=z-a
  history={int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())for v,t,created,day in H if t}
  C['historyWindows']+=bool(history)
  if history:
   for x in range(a,z-3):
    C['historyU32Tests']+=1
    v=struct.unpack_from('<I',b,x)[0]
    if v in history:
     C['exactHistoryU32']+=1;timeOffsets[c,'u32',x-a]+=1;timeRows.append([h,i,c,a,z,x,x+4,'u32'])
    if x+8<=z:
     C['historyFiletimeTests']+=1
     high,low=struct.unpack_from('<II',b,x);ticks=(high<<32)|low;sec=ticks//10000000-11644473600
     if sec in history:
      C['filetimeFloorHistory']+=1;timeOffsets[c,'filetime',x-a]+=1;timeRows.append([h,i,c,a,z,x,x+8,'filetime'])
  q=prev[1];qe,name=string(b,q);assert name==prev[4]and qe<=a
  hq=own[0][0]+4;he,hname=string(hb,hq);assert name==hname
  if b[q:qe]!=hb[hq:he]:C['sourceEncodingMismatch']+=1;continue
  value=b[q:qe]
  C['nonemptyNameWitness']+=bool(name)
  if not name:continue
  matches=[]
  for x in range(a,z-3):
   if b[x:x+3]!=wide or b[x+3]in(0,255):continue
   end=x+4+2*b[x+3]
   if end>z:continue
   C['boundedNonemptyStrings']+=1
   if b[x:end]!=value:continue
   C['exactOwnNameCopy']+=1;C['copyBytes']+=end-x;copyScopes.add((h,i,a,z));copyFiles.add(h)
   other=[]
   for r in hd:
    if r[4]==cid:continue
    u=r[0]+4;v,_=string(hb,u)
    if hb[u:v]==value:other.append([r[4],u,v])
   C['alsoSibling']+=bool(other)
   for dx in(-4,-2,2,4):
    C['shiftTests']+=3
    shift['target'+str(dx)]+=b[x+dx:end+dx]==value
    shift['node'+str(dx)]+=b[q+dx:qe+dx]==value
    shift['header'+str(dx)]+=hb[hq+dx:he+dx]==value
   rows.append([h,i,c,len(b),sha256(b).hexdigest(),a,z,x,end,cid,q,qe,mh,hq,he,sha256(hb).hexdigest(),other]);by[c]+=1
assert proc.wait()==0 and not W
C['copyScopes']=len(copyScopes);C['copyFiles']=len(copyFiles)
last={}
for h,i,c,n,hs,a,z,x,end,*_ in sorted(rows):
 assert last.get((h,i,a,z),a)<=x<end<=z;last[h,i,a,z]=end
print(json.dumps(dict(counts=C,byCode=by,shifted=shift,rows=sorted(rows),refused=sorted(refused),timeOffsets=[[c,k,p,n]for(c,k,p),n in sorted(timeOffsets.items())],timeRows=sorted(timeRows)),sort_keys=True,separators=(',',':')))
