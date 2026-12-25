"""Check short CMgr document metadata against earlier literal objects in the same named scope."""
import argparse,base64,collections,json,lzma,struct,subprocess,sys,re
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','source2567','source2570','source2581','source2585','source2586'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP330'));from external_document_spans import EXTERNAL,read,simple_name
sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers,string
BAD=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
W=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']:
  if(l,r)==('managerObjects.configurationString','managerCreationList.creationListClass'):W[h,i].append((c,a,z,n))
paths=(p.source2567,p.source2570,p.source2581,p.source2585,p.source2586)
if paths==('-','-','-','-','-'):
 lines=[]
 for line in sys.stdin:
  if line.strip()=='END':break
  lines.append(line.strip())
 raw=[base64.b64decode(x)for x in json.loads(''.join(lines))]
else:raw=[Path(x).read_bytes()for x in paths]
pins={
'original':('032d8c5d3c6f9d3784d2ebe2ef2c882a136d3973a4d645458536b7be836b9a2d','8344bbb8141f0840d3f90e1849d8612b9372d8321e60f8458d066719fe1374ee','f6fd6301582512923003caf7fff63837e72ec52473a22dd76a86090e386260b2','c04891dc975606cf1566160a5d7a3c1ab6b9535ffa1351197e9e6b5aa27f827b','874a7df4456be8f044a628026b785cd793894c76459fcd774f8ace117347d841'),
'net':('bc8820d0e5a3f76a1525595ab1b01b711aee6f0ae6bae843e806b96af4e0ff0a','fb1137deae39d6fae69fb5136471866c650080deeea6f8e13a51b239d726fc78','741d7edadd1ac9ceb706c3ebac6491170139d4bbb9c4d15d9e34d19be7556b38','77b2629ccbd36307352361a79e0b0ba0f8a1b8143407a8dff8d935a24ea6f9d8','332ca2d5e07305ab6160ed568b5295a30d87c8783aa7fdcaff839aec3c664e6c')
}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
SOURCES=collections.defaultdict(list)
for exp,blob in zip((2567,2570,2581,2585,2586),raw):
 for r in json.loads(lzma.decompress(blob))['rows']:
  srcSize=srcSha=None
  if exp==2567:h,c,i=r[:3];a,z,l,q=r[6:10]
  else:
   if exp==2570:h,c,i=r[:3];fields=r[5]
   else:h,i,c=r[:3];fields=r[-1];srcSize,srcSha=r[4:6]
   first=[(a,z)for a,z,k in fields if k.endswith('pairedPartPathCString')]
   second=[(a,z)for a,z,k in fields if k.endswith('pairedPartBasenameCString')]
   if not first or not second:continue
   assert len(first)==len(second)==1
   a,z=first[0];l,q=second[0]
  SOURCES[h].append((i,c,a,z,l,q,exp,srcSize,srcSha))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2|Header2|Config-\\d+-ModelHeader)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in W])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();proof=[];by=collections.Counter();refused=[];headerProof=[];headerBy=collections.Counter();sourceMultiplicity=collections.Counter()
wide=bytes.fromhex('fffeff')
def objects(b,a,c):
 try:handles,v,body,inline,k,stop,label=read(b,a,c)
 except BAD:return None
 if len(v)!=2 or not v[0]or not v[1]or not all(len(x)==3 for x in handles):return None
 spans=[(handles[0][1],handles[0][2]),(handles[1][1],handles[1][2]),(k,stop)]
 if not all(b[x:x+3]==wide for x,z in spans):return None
 return tuple(b[x:z]for x,z in spans),spans,stop
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net' and h in orig:continue
 d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr}
 if 'CMgr'not in d:continue
 i,b=d['CMgr']
 if p.mode=='original':bounds=W.pop((h,i),[])
 else:bounds=[(c,0,len(b),len(b))]
 if not bounds:continue
 C['files']+=1
 try:
  hh={r[4]:r[6]for r in headers(d['CMgrHdr2'][1],c)[0]};nodes=manager(b)
 except (KeyError,*BAD):
  C['scopeRefused']+=1;continue
 scope={r[0]:(r[3],hh.get(r[3])==r[4])for r in nodes}
 order=sorted(scope);literal=collections.defaultdict(list)
 for m in re.finditer(re.escape(EXTERNAL),b):
  k=bisect_right(order,m.start())-1
  if k<0:continue
  left=order[k];right=order[k+1]if k+1<len(order)else len(b)
  v=objects(b,m.end(),c)
  if v and v[2]<=right:literal[left].append((m.start(),*v))
 C['literalSources']+=sum(map(len,literal.values()))
 hSources=collections.defaultdict(list);byId={ii:(nn,base64.b64decode(vv))for ii,nn,vv in rr}
 for ii,cc,a0,z0,l0,r0,exp,srcSize,srcSha in SOURCES[h]:
  assert cc==c and ii in byId
  nm,data=byId[ii];assert re.fullmatch(r'(?:Contents/)?(?:Header2|Config-\d+-ModelHeader)',nm,re.I)
  assert 0<=a0<z0<=l0<r0<=len(data)
  if srcSize is not None:assert len(data)==srcSize and sha256(data).hexdigest()==srcSha
  p0,t0=string(data,a0);p1,t1=string(data,l0)
  assert p0==z0 and p1==r0 and t0.casefold().endswith('.sldprt')and simple_name(t0)==simple_name(t1)
  hSources[(data[a0:z0],data[l0:r0])].append([ii,a0,z0,l0,r0,exp,sha256(data).hexdigest()])
 C['filesWithPairedHeaderSource']+=bool(hSources)
 C['pairedHeaderSources']+=sum(len(v0)for v0 in hSources.values())
 for cc,A,Z,n in bounds:
  assert cc==c and n==len(b)
  for a in range(A,Z-3):
   if not 0x8000<=struct.unpack_from('<H',b,a)[0]<65535 or b.find(wide,a+2,min(Z,a+20))<0:continue
   k=bisect_right(order,a)-1
   if k<0:continue
   left=order[k];right=order[k+1]if k+1<len(order)else len(b)
   if not scope[left][1]or not literal[left]:continue
   v=objects(b,a+2,c)
   if not v or v[2]>min(Z,right):continue
   key,spans,stop=v
   prior=[x for x in literal[left]if x[0]<a and x[3]<=a]
   if not prior:continue
   C['boundedCandidates']+=1
   C['candidatesWithPairedHeaderSource']+=bool(hSources)
   headerOptions=hSources.get(key[:2],[])
   if headerOptions:
    C['headerPairCopies']+=1;headerBy[c]+=1;sourceMultiplicity[len(headerOptions)]+=1
    shift0=sum((test:=objects(b,a+2+d0,c))is not None and test[0][:2]==key[:2]for d0 in(-4,-2,2,4)if a+2+d0>=0)
    C['headerShiftedMatches']+=shift0;C['headerShiftTests']+=4
    headerProof.append([h,i,c,len(b),sha256(b).hexdigest(),a,stop,left,spans[:2],sorted(headerOptions)])
   other=[(node,x)for node,sources in literal.items()if node!=left for x in sources if x[1][:2]==key[:2]]
   C['otherNamedScopePair']+=bool(other)
   same=[x for x in literal[left]if x[0]<a and x[1][:2]==key[:2] and x[3]<=a]
   if not same:
    if other:refused.append([h,i,c,a,left,spans,[[node,x[0],x[2]]for node,x in other]])
    continue
   C['exactPairCopies']+=1;C['thirdCStringEqual']+=any(x[1][2]==key[2]for x in same)
   by[c]+=1
   shifted=sum((trial:=objects(b,a+2+d0,c))is not None and trial[0][:2]==key[:2] for d0 in(-4,-2,2,4)if a+2+d0>=0)
   C['shiftedMatches']+=shifted;C['shiftTests']+=4
   proof.append([h,i,c,len(b),sha256(b).hexdigest(),a,stop,left,spans,[[x[0],x[2]]for x in same]])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,byCode=by,headerByCode=headerBy,sourceMultiplicity=sourceMultiplicity,rows=sorted(proof),otherScope=sorted(refused),headerPairs=sorted(headerProof)),sort_keys=True,separators=(',',':')))
