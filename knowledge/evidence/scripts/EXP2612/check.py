"""Look for repeated History release/day pairs within bounded named metadata scopes."""
import sys,json,lzma,base64,subprocess,struct
from hashlib import sha256
from collections import Counter,defaultdict
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers,string
mode=sys.argv[4];P=(S/'EXP1113/checked-build-pairs.json.xz').read_bytes()
assert sha256(P).hexdigest()=='1d3fde3f10b147f550725bb07dc48775f6ac73f38f1438434c10efc3dbf897bf'
scope=base64.b64decode(sys.argv[5]) if len(sys.argv)>5 else (Path(__file__).resolve().parent/'original-windows.json.xz').read_bytes()
G=json.loads(lzma.decompress(scope));assert sha256(lzma.decompress(scope)).hexdigest()=='61d1003d83aea50c8656ff14e669929591c1d905387597feb212bc2d88f9f946'
want={(h,i,a,z)for h,i,c,a,z,l,r,n in G};all0=json.loads(lzma.decompress(P))['rows']
W=defaultdict(list)
for r in all0:
 if r['sample']!=('rf2794-original-creation-catalogue' if mode=='original'else'rf2794-net-creation-catalogue'):continue
 if not (r['anyHistory']or r['independentFiles'])or any(a or b for s,a,b in r['controls']):continue
 if mode=='original'and not any(h==r['file'] and i==r['stream']and a==r['at']+40 for h,i,a,z in want):continue
 W[r['file']].append(r)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"

p=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps({'rows':[[h]for h in W]}),'original'],stdout=subprocess.PIPE)
C=Counter();by=Counter();copies=Counter();shifts=Counter();positive=[];candidateGroups=Counter();refused=[];checked=[]
for line in p.stdout:
 h,c,rr,H=json.loads(line);d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr}
 i,b=d['CMgr']
 try:
  hi,hb=d['CMgrHdr2'];nodes=manager(b);hd,_=headers(hb,c)
 except (AssertionError,KeyError,ValueError,IndexError,struct.error,UnicodeError):
  C['headerRefused']+=len(W.pop(h));continue
 history={(v,day)for v,t,created,day in H if v and day}
 for row in W.pop(h):
  assert row['stream']==i and row['code']==c
  t=row['at'];a=t+40;prev=[x for x in nodes if x[0]<t];next0=[x for x in nodes if x[0]>a]
  C['sourceRows']+=1
  if not prev or not next0:
   C['unbounded']+=1;C['missingPrevious']+=not bool(prev);C['missingNext']+=not bool(next0);refused.append([h,i,c,t,'unbounded',bool(prev),bool(next0)]);continue
  prev=prev[-1];z=next0[0][0]
  if not (prev[3]==row['config'] and len([r for r in hd if r[4]==prev[3]and r[6]==prev[4]])==1): C['scopeRefused']+=1;continue
  if mode=='original'and z-a!=638:C['widthRefused']+=1;continue
  if z-a>65536:C['tooWide']+=1;continue
  C['boundedBytes']+=z-a
  if mode=='original':assert (h,i,a,z)in want;want.remove((h,i,a,z))
  assert len(b)>=z and list(struct.unpack_from('<I',b,t+25))+[struct.unpack_from('<I',b,t+37)[0]]==row['stored']
  C['bounded']+=1;by[c]+=1
  own=tuple(row['stored'])in history
  C['sameFileBuildPair']+=own
  checked.append([h,i,c,len(b),sha256(b).hexdigest(),sha256(hb).hexdigest(),a,z,t,prev[3],own,prev[0],prev[1]])
  for x in range(a,z-4):
   # Compare candidate release/day fields, without interpreting other bytes.
   v=struct.unpack_from('<H',b,x)[0]
   for step in (2,4,8,12):
    if x+step+3>z:continue
    C['pairTests']+=1
    day=int.from_bytes(b[x+step:x+step+3],'little')
    if (v,day) not in history:continue
    C['exactHistoryPairs']+=1;copies[step,x-a]+=1
    if (v,day)==tuple(row['stored']):C['exactKnownPair']+=1
    for dx in(-4,-2,2,4):
     C['shiftTests']+=1
     if a<=x+dx and x+step+3+dx<=z and (struct.unpack_from('<H',b,x+dx)[0],int.from_bytes(b[x+step+dx:x+step+dx+3],'little'))in history:shifts[dx]+=1
    positive.append([h,i,c,a,z,x,x+step,step,own])
assert p.wait()==0 and not W
assert mode!='original'or not want
print(json.dumps(dict(counts=C,byCode=by,copies=[[s,x,k]for(s,x),k in sorted(copies.items())],shifted=shifts,rows=sorted(positive),checked=sorted(checked),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
