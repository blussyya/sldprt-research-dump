"""Check field framing before independently parsed named CMgr nodes."""
import sys,json,lzma,base64,subprocess,struct,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers,string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64' else(S/f'EXP2558/{mode}.json.xz').read_bytes()
Q=(S/f'EXP1166/{mode}-cmgr-clocks.json.xz').read_bytes()
assert (sha256(P).hexdigest(),sha256(Q).hexdigest())=={'original':('faf567bec47de77bd92bf3ba891eeb10c020cf9eecdea22720599f7559ecaa1a','8b8131aacade1c9064477f229778f2c44435ef146d15ce3d17495e1332e3a9b2'),'net':('97363e864aba86da2b5dc2f110da68146668da976fe5ac9821af864b7faf10ae','6dd14da6fd9eeb3822591fb8529596707839a658e1cfe6fc0988572784b8c269')}[mode]
G=collections.defaultdict(list);R=collections.defaultdict(list)
for h,i,c,cfg,order,aa,bb,at,copy,*_ in json.loads(lzma.decompress(Q)):
    if copy is not None:G[h].append([i,c,cfg,order,at,copy])
for h,c,i,a,z,fields in json.loads(lzma.decompress(P))['rows']:
    start=max(v for u,v,k in fields if k=='emptyUnicodeCString')
    R[h[:8]].append([h,i,c,start,a,z])
W=set(G)|set(R)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
node=node.replace('!wanted.has(h)','!wanted.has(h.slice(0,8))')
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();groups=collections.defaultdict(collections.Counter);zeros=collections.defaultdict(list);rows=[];shift=collections.Counter()
expected={('clockCopy',2):[(1,2)],('clockCopy',6):[(1,2),(5,6)],('clockCopy',10):[(1,2),(5,6),(7,10)],('rootNoClock',56):[(0,1),(3,5),(14,16),(18,32),(33,42),(55,56)],('rootNoClock',60):[(0,1),(3,5),(14,16),(18,32),(33,42),(55,56),(59,60)],('rootNoClock',64):[(0,1),(3,5),(14,16),(18,32),(33,42),(55,56),(59,60),(61,64)]}
def ranges(bits):
 out=[]
 for i,v in enumerate(bits):
  if not v:continue
  if out and out[-1][1]==i:out[-1][1]+=1
  else:out.append([i,i+1])
 return out
for line in proc.stdout:
    h,c,rr,H=json.loads(line);p=h[:8];assert p in W;W.remove(p)
    d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr};i,b=d['CMgr'];j,hb=d['CMgrHdr2']
    nodes=manager(b);hd,_=headers(hb,c);by={r[3]:r for r in nodes};H2={r[4]:r for r in hd}
    def own(node):
        hr=H2[node[3]];q,he=hr[0]+4,None
        he,name=string(hb,q);qe,n=string(b,node[1])
        return name==n==node[4] and hb[q:he]==b[node[1]:qe]
    windows=[]
for ii,cc,cfg,order,t,x in G.pop(p,[]):
        assert(i,c)==(ii,cc)
        nd=by[cfg];z=nd[0];assert b[t:t+8]==b[x:x+8] and x+8<z and z-x in(10,14,18) and own(nd)
        windows.append(['clockCopy',x+8,z])
    for hh,ii,cc,a,z,rootStop in R.pop(p,[]):
        assert(h,i,c)==(hh,ii,cc)and z==nodes[0][0]and own(nodes[0])and b[a-4:a]==bytes.fromhex('fffeff00') and a<z
        windows.append(['rootNoClock',a,z])
    for kind,a,z in windows:
        assert 0<z-a<=128
        raw=b[a:z];k=(kind,z-a);dig=sha256(raw).hexdigest()
        C[kind]+=1;groups[k][dig]+=1;zeros[k].append([v==0 for v in raw])
        fields=expected[k];assert all(raw[u:v]==bytes(v-u)for u,v in fields)
        for dx in(-4,-2,2,4):
            shift[kind,z-a,dx]+=all(b[a+u+dx:a+v+dx]==bytes(v-u)for u,v in fields)
        rows.append([h,i,c,len(b),sha256(b).hexdigest(),kind,a,z,dig,[list(f)for f in fields]])
assert proc.wait()==0 and not W and not G and not R
print(json.dumps(dict(sourceRootSHA256=sha256(P).hexdigest(),sourceClockSHA256=sha256(Q).hexdigest(),counts=C,groups=[[k,n,sorted(v.items()),ranges([all(w[i]for w in zeros[k,n])for i in range(n)])]for(k,n),v in sorted(groups.items())],shifted=[[k,n,d,v]for(k,n,d),v in sorted(shift.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
