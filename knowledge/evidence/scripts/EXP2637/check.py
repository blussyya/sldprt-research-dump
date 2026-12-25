"""Compare exact counted document-path copies between Header2 and CMgr."""
import sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2567/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'032d8c5d3c6f9d3784d2ebe2ef2c882a136d3973a4d645458536b7be836b9a2d','net':'bc8820d0e5a3f76a1525595ab1b01b711aee6f0ae6bae843e806b96af4e0ff0a'}[mode]
W=collections.defaultdict(list)
for h,c,i,a,bound,stop,x,y,lo,hi,fields in json.loads(lzma.decompress(P))['rows']:
    assert y+2==lo and x<y and lo<hi
    W[h].append([c,i,x,y,lo,hi])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
node=node.replace('CMgr|CMgrHdr2','CMgr|Header2')
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];shift=collections.Counter();refused=[];pairs=[]
def basename(t):return t.replace('\\','/').rsplit('/',1)[-1].casefold().removesuffix('.sldprt')
def extent(b,a,z):
    if not(0<=a<a+4<=z<=len(b))or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
    e=a+4+2*b[a+3]
    return e if e<=z else None
for line in proc.stdout:
    h,c,rr,H=json.loads(line)
    d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr};i,b=d['CMgr'];j,hb=d['Header2']
    for cc,jj,x,y,lo,hi in W.pop(h):
        assert(c,j)==(cc,jj)and extent(hb,x,y)==y and extent(hb,lo,hi)==hi
        ey,p=string(hb,x);eh,t=string(hb,lo)
        assert(ey,eh)==(y,hi)and p and t and p.casefold().endswith('.sldprt')and basename(p)==basename(t)
        C['sourcePaths']+=1;hitBy={}
        for kind,source,a,z in [('path',hb[x:y],x,y),('basename',hb[lo:hi],lo,hi)]:
            hits=[];u=b.find(source)
            while u>=0:
                v=u+len(source)
                assert extent(b,u,v)==v
                hits.append([u,v])
                for dx in(-4,-2,2,4):
                    C[kind+'ShiftTests']+=1;shift[kind,dx]+=extent(b,u+dx,v)==v and b[u+dx:v]==source
                u=b.find(source,u+1)
            C[kind+'Hits']+=len(hits);C[kind+'Files']+=bool(hits);hitBy[kind]=hits
            rows.append([h,i,c,len(b),sha256(b).hexdigest(),j,a,z,kind,len(source),hits])
        joined=[]
        for u,v in hitBy['path']:
            for aa,zz in hitBy['basename']:
                if aa==v+2:
                    joined.append([u,v,aa,zz]);C['pairedHighTag']+=0x8000<=int.from_bytes(b[v:aa],'little')<0xffff
                    for dx in(-4,-2,2,4):
                        C['pairShiftTests']+=1;shift['pair',dx]+=b[u+dx:v+dx]==hb[x:y]and b[aa+dx:zz+dx]==hb[lo:hi]
        C['pairedPaths']+=len(joined);C['pairedFiles']+=len(joined)==1
        pairs.append([h,i,c,x,y,lo,hi,joined])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,shifted=[[k,d,n]for(k,d),n in sorted(shift.items())],rows=sorted(rows),pairs=sorted(pairs),refused=refused),sort_keys=True,separators=(',',':')))
