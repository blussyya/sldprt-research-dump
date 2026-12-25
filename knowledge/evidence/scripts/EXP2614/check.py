"""Compare opaque metadata bridges enclosed by two checked external-record CStrings."""
import sys,json,lzma,base64,subprocess,struct
from hashlib import sha256
from collections import Counter,defaultdict
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP191'));from manager import string
mode=sys.argv[4]
ids=(2584,2585,2586,2591,2592)
if len(sys.argv)>5:raw=[base64.b64decode(x)for x in sys.argv[5:]]
else:raw=[(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in ids]
assert [sha256(x).hexdigest()for x in raw]=={"original":["708bcf0572efcf52d6243c5472943d42caf5d4b24e3664005efe4b8ac81ab849","c04891dc975606cf1566160a5d7a3c1ab6b9535ffa1351197e9e6b5aa27f827b","874a7df4456be8f044a628026b785cd793894c76459fcd774f8ace117347d841","1c1f9b81502c55ca6428670454c3efb3a839fcd1f0b7cc9977dff20142df2982","2c4e113bb55e5041a5b1485f068389c30bff43ee1e081d19893cba3a796fd2d1"],"net":["34dbc95e08934710fd93e53504aad441e33b96bb7a2cf6e8faa2cf2737a63a74","77b2629ccbd36307352361a79e0b0ba0f8a1b8143407a8dff8d935a24ea6f9d8","332ca2d5e07305ab6160ed568b5295a30d87c8783aa7fdcaff839aec3c664e6c","b53ad31cef35db08129f446b641d423a85851b5b9d1801c6e39a18d6c18c936f","72ab732184b8849806b2af446d3baa44e21b25913d3db37c1f84b10752eec51d"]}[mode]
Q=defaultdict(dict)
for exp,B in zip(ids[:-1],raw[:-1]):
 D=json.loads(lzma.decompress(B))
 for r in D['rows']:
  h,i,c,cfg,n,hs=r[:6];fields=r[-1]
  for (a,z,k),(l,r,k0)in zip(fields,fields[1:]):
   if k not in ('modelHeader.opaqueUnicodeCString','headerLog.opaqueUnicodeCString','headerLog.externalShapeInlineCStringUnknownRole')or k0 not in ('modelHeader.opaqueUnicodeCString','headerLog.opaqueUnicodeCString','headerLog.externalShapeFinalCStringUnknownRole'):continue
   if l-z!=(18 if c>=14000 else 17):continue
   # Only the actual between-string bridge in a complete checked record.
   key=(i,z,l);assert key not in Q[h];Q[h][key]=[c,n,hs,a,r,exp]
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|Config-\\d+-ModelHeader)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Map(JSON.parse(process.argv[3]).rows);\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const ix=new Set(wanted.get(h));const mgr=all.find((x,i)=>ix.has(i)&&appropriate.test(x.name));\n if(!mgr)continue;\n const saved=all.filter((x,i)=>appropriate.test(x.name)&&(ix.has(i)||/(?:^|\\/)History$/i.test(x.name)));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"




W=Q
E={}
for h,c,i,n,hs,peers in json.loads(lzma.decompress(raw[-1]))['rows']:
 scope={i,*[x[0]for x in peers]}
 for j in scope:E[h,j]=(c,n,hs,sorted(scope-{j}))
requests=[]
for h,R in W.items():
 ix={k[0]for k in R}
 for k in R:
  if (h,k[0])in E:ix.update(E[h,k[0]][3])
 requests.append([h,sorted(ix)])
p=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps({'rows':requests}),'original'],stdout=subprocess.PIPE)
C=Counter();B=Counter();rows=[];positive=[];controls=Counter();equals=[];union={};eqShift=Counter()
for line in p.stdout:
 h,c,rr,H=json.loads(line)
 values={i:(n,base64.b64decode(v))for i,n,v in rr};R=W.pop(h)
 candidates=[]
 for (i,a,z),(c0,n,hs,l,r,exp)in sorted(R.items()):
  name,b=values[i]
  assert c==c0 and len(b)==n and sha256(b).hexdigest()==hs
  assert name.rsplit('/',1)[-1]=='Header2' or name.rsplit('/',1)[-1].startswith('Config-')
  assert b[l:l+3]==bytes.fromhex('fffeff') and b[z:z+3]==bytes.fromhex('fffeff')
  assert string(b,l)[0]==a and string(b,z)[0]==r and z-a==(18 if c>=14000 else 17)
  C['bridges']+=1;B[c,z-a]+=1
  candidates.append((i,a,z,b[a:z],exp,hs,n,l,r))
  if (h,i)in E:
   c1,n1,hs1,targets=E[h,i];assert (c1,n1,hs1)==(c,n,hs) and targets
   C['equalSources']+=1
   union[h,i,a,z]=z-a
   for j in targets:
    name0,b0=values[j];assert b0==b and len(b0)==n and sha256(b0).hexdigest()==hs
    assert string(b0,l)[0]==a and string(b0,z)[0]==r
    C['equalTargetReads']+=1;union[h,j,a,z]=z-a
    for dx in(-4,-2,2,4):
     C['equalShiftTests']+=1;eqShift[dx]+=b0[a+dx:z+dx]==b[a:z]
   equals.append([h,i,c,n,hs,l,a,z,r,exp,targets])
 for i,a,z,v,exp,hs,n,l,r in candidates:
  C['withSameStreamPeer']+=any(j==i and (u,k)!=(a,z)for j,u,k,*_ in candidates)
  peers=[(j,u,k,ex,hsh)for j,u,k,v0,ex,hsh,*_ in candidates if (j,u,k)!=(i,a,z)and v0==v]
  C['exactPeer']+=bool(peers);C['exactSameStreamPeer']+=any(j==i for j,u,k,*_ in peers)
  if peers:
   for j,u,k,ex,hsh in peers:
    src=values[j][1]
    for dx in(-4,-2,2,4):
     C['shiftTests']+=1;controls[dx]+=src[u+dx:k+dx]==v
   positive.append([h,i,c,n,hs,l,a,z,r,exp,peers])
  rows.append([h,i,c,n,hs,l,a,z,r,exp,bool(peers)])
assert p.wait()==0 and not W
C['equalUnion']=len(union);C['equalUnionBytes']=sum(union.values());C['equalFiles']=len({r[0]for r in equals})
print(json.dumps(dict(counts=C,byCode=[[c,w,n]for(c,w),n in sorted(B.items())],shifted=controls,equalShifted=eqShift,rows=sorted(rows),positive=sorted(positive),equal=sorted(equals)),sort_keys=True,separators=(',',':')))
