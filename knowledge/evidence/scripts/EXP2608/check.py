"""Corroborate the final literal document string with named CMgr metadata without selection."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys,re
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','target'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import EXTERNAL,read
sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers,string
BAD=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)
raw=base64.b64decode(sys.stdin.read())if p.target=='-'else Path(p.target).read_bytes()
pin={'original':'bbd2c3d8c9c13d818598d2e9f02ee0ada7418c9b9e1f22212e20da366ca98345','net':'8c642b5111b150fb54e9b67b9073ae7cf6259851e4a7a17a7f329f986bb0bbc4'}[p.mode]
assert sha256(raw).hexdigest()==pin
T=json.loads(lzma.decompress(raw));W=collections.defaultdict(list)
for h,i,c,n,hs,a,z,window,fields in T['rows']:
 if fields[2][1]-fields[2][0]==4:W[h].append([i,c,n,hs,a,z,window,fields])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();shift=collections.Counter();rows=[];refused=[]
wide=bytes.fromhex('fffeff')
for line in proc.stdout:
 h,c,rr,H=json.loads(line);d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr}
 i,b=d['CMgr'];records=W.pop(h)
 for ii,cc,n,hs,a,z,window,fields in records:
  assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
  handles,values,body,inline,k,stop,label=read(b,a+len(EXTERNAL),c)
  assert stop==z and fields[2][:2]==[handles[0][1],handles[0][2]]and fields[3][:2]==[handles[1][1],handles[1][2]]
  assert b[k:k+3]==wide and string(b,k)[0]==stop
  C['emptyFirstTargets']+=1
  if not label:C['emptyFinal']+=1;refused.append([h,i,c,a,k,z,'emptyFinal']);continue
  C['nonemptyFinal']+=1
  try:
   mh,hb=d['CMgrHdr2'];hd,_=headers(hb,c);nodes=manager(b)
  except (KeyError,*BAD):
   C['namedScopeRefused']+=1;refused.append([h,i,c,a,k,z,'namedScope']);continue
  order=[r[0]for r in nodes];j=bisect_right(order,a)-1
  if j<0 or (j+1<len(order)and z>order[j+1]):
   C['namedScopeRefused']+=1;refused.append([h,i,c,a,k,z,'scopeBoundary']);continue
  node0=nodes[j];cid=node0[3];own=[r for r in hd if r[4]==cid and r[6]==node0[4]]
  if len(own)!=1:C['namedScopeRefused']+=1;refused.append([h,i,c,a,k,z,'nameJoin']);continue
  C['sameNamedScope']+=1;H0=own[0]
  q=node0[1];nend,name=string(b,q);assert name==node0[4]
  hq=H0[0]+4;hend,hn=string(hb,hq);assert hn==name and hend<=H0[1]
  target=b[k:z];sameNode=b[q:nend]==target;sameHeader=hb[hq:hend]==target
  other=[]
  for r in hd:
   if r[4]==cid:continue
   p0=r[0]+4;p1,txt=string(hb,p0)
   if hb[p0:p1]==target:other.append([r[4],p0,p1])
  C['ownNamedNodeExact']+=sameNode;C['ownHeaderNameExact']+=sameHeader;C['otherHeaderNameExact']+=bool(other)
  if not(sameNode and sameHeader):
   refused.append([h,i,c,a,k,z,'differentNamedScope',sameNode,sameHeader,len(other)]);continue
  C['bothExact']+=1;C['bothExactAlsoOther']+=bool(other);by[c]+=1
  for dx in(-4,-2,2,4):
   C['shiftTests']+=3
   shift['target'+str(dx)]+=b[k+dx:z+dx]==target
   shift['node'+str(dx)]+=b[q+dx:nend+dx]==target
   shift['header'+str(dx)]+=hb[hq+dx:hend+dx]==target
  rows.append([h,i,c,n,hs,a,k,z,cid,q,nend,mh,hq,hend,sha256(hb).hexdigest(),window,other])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=pin,counts=C,byCode=by,shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
