import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP582'));from linked_atom_graph import PATTERN,rows as graphrows,verify_graph,ERRORS
sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(raw,separators=(',',':')))\n"
rank=subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'])
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n,k in json.loads(rank):W[h].append((i,c,a,z,l,r,n))
APP={(r['file'],r['stream'],r['graphStart'],r['start'],r['end'])for r in json.loads(lzma.decompress((S/f'EXP1240/{p.mode}-graph-appendix.json.xz').read_bytes()))['rows']if r['result']in('exact','contracted')}
K=collections.defaultdict(list)
for row in json.loads(lzma.decompress((S/f'EXP1110/{p.mode}-rosters.json.xz').read_bytes()))['rows']:
 if 'rows'in row and len(row['rows'])>=2:K[row['file']].append(row)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in K])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];shifted=[];by=collections.Counter();families=collections.Counter();edgeWitnesses=[]
def u32(b,q):return struct.unpack_from('<I',b,q)[0]
for line in proc.stdout:
 h,c,rr,H=json.loads(line);d={i:(n,base64.b64decode(v))for i,n,v in rr}
 bs=[(i,b)for i,(n,b)in d.items()if n.endswith('CMgr')];assert len(bs)==1
 i,b=bs[0];hd=[b for _,(n,b)in d.items()if n.endswith('CMgrHdr2')]
 try:nodes=sorted(manager(b));heads={r[4]:r for r in headers(hd[0],c)[0]}
 except ERRORS:C['managerRefused']+=1;K.pop(h);continue
 except IndexError:C['managerRefused']+=1;K.pop(h);continue
 scope=[r for r in nodes if r[3]in heads and heads[r[3]][6]==r[4]]
 def own(a,z):
  before=[r for r in nodes if r[0]<=a]
  if before and before[-1]not in scope:return None
  if any(a<r[0]<z for r in nodes):return None
  return before[-1][3]if before else -1
 for earlier in K.pop(h):
  if earlier['stream']!=i:continue
  g=earlier['graph']
  try:rs,_,end=graphrows(b,g+8);verify_graph(rs,collections.Counter())
  except ERRORS:continue
  count=len(earlier['rows']);source=earlier['start'];stop=source+4+8*count
  raw=struct.pack('<I',count)+b''.join(struct.pack('<II',k,v)for k,v in earlier['rows'])
  assert b[source:stop]==raw and stop<g
  keys=[v[0]for v in earlier['rows']];assert keys==sorted(set(keys))and {r0[0]for r0 in rs}<=set(keys)
  owner=own(source,stop)
  if owner is None:C['noSourceScope']+=1;continue
  C['typedSources']+=1
  edgeAt=earlier['edgeCountAt'];links=earlier['links'];src=struct.pack('<I',len(links))+b''.join(struct.pack('<II',x,y)for x,y in links)
  if len(links)>=2:assert b[edgeAt:edgeAt+len(src)]==src;C['edgeSources']+=1
  if p.mode=='original':windows=W[h]
  else:
   a=next((r[0]for r in reversed(nodes)if r[0]<=source),0);z=next((r[0]for r in nodes if r[0]>source),len(b))
   windows=[(i,c,a,z,'sameConfig','sameConfig',len(b))]
  opts=[]
  for ii,cc,a,z,l,r,n in windows:
   assert ii==i and cc==c and n==len(b)
   if len(links)>=2:
    jj=b.find(src,max(a,end),z)
    while jj>=0:
     if own(jj,jj+len(src))==owner:
      C['edgeCopies']+=1;C['edgeBytes']+=len(src)
      known=(h,i,g,jj,jj+len(src))in APP
      C['edgeCopyKnownAppendix']+=known
      edgeWitnesses.append([h,i,c,g,edgeAt,jj,jj+len(src),known])
     jj=b.find(src,jj+1,z)
   j=b.find(raw,max(a,end),z)
   while j>=0:
    if own(j,j+len(raw))==owner:opts.append([j,a,z,l,r])
    else:C['otherScopeCopies']+=1
    j=b.find(raw,j+1,z)
  if len(opts)!=1:
   C['noTarget'if not opts else 'multipleTargets']+=1;continue
  j,a,z,l,r=opts[0]
  assert end<=j and a<=j<j+len(raw)<=z
  C['exactCopy']+=1;C['copyBytes']+=len(raw);C['keys']+=count
  by[c]+=1;families[l,r]+=1
  for dx in(-4,-2,2,4):
   if a<=j+dx and j+dx+len(raw)<=z and b[j+dx:j+dx+len(raw)]==raw:shifted.append([h,i,j,dx])
  rows.append([h,i,c,a,z,len(b),g,end,source,stop,j,j+len(raw),count,owner,l,r])
assert proc.wait()==0 and not K
assert len({(r[0],r[1],r[10],r[11])for r in rows})==len(rows)
print(json.dumps(dict(counts=C,bySaveCode=by,rows=sorted(rows),shifted=sorted(shifted),edgeWitnesses=sorted(edgeWitnesses),families=sorted([*k,n]for k,n in families.items())),separators=(',',':'),sort_keys=True))
