"""Bound the later opaque counted frames in the checked alternate CusProps layout."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=base64.b64decode(''.join(raw))
else:P=(S/f'EXP2544/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'57ee20d46b0dcd0f4dedaddacf57a71bb744b6776cf6602dcc2f16c992b9ca04','net':'8b441ef996596018b24571cb02dc43606e43d0ffc1dbba8dfde9c2a5fd06a767'}[mode]
D=json.loads(lzma.decompress(P));W=collections.defaultdict(list)
for h,i,c,n,hs,k,a,z,s,fields in D['rows']:W[h].append([i,c,n,hs,k,a,z,s,fields])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def counted(b,p,end):
    if p<0 or p+4>end or b[p:p+3]!=bytes.fromhex('fffeff')or b[p+3]==255:return None
    z=p+4+2*b[p+3]
    return z if z<=end else None
def literal(s):return b'\xff\xff\x01\x00'+struct.pack('<H',len(s))+s.encode('ascii')
EX=literal('moCusPropMassPropEle_c')
C=collections.Counter();rows=[];refused=[];shift=collections.Counter();by=collections.Counter();suffixNonzero=collections.Counter()
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CusProps'));b=base64.b64decode(v)
    for ii,cc,n,hs,k,a,z,s,fields in W.pop(h):
        assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
        assert EX not in b[a:z]and b[a:a+4]==bytes(4)
        fs=[(x,y)for x,y,role in fields if role=='cusProps.boundedOpaqueUnicodeCString']
        assert len(fs)==2 and fs[0][0]==a+4 and fs[0][1]==fs[1][0]
        assert all(counted(b,x,z)==y for x,y in fs)
        x,t,role=fields[-1];assert role=='cusProps.advancedPropertyLocalClassTagLE16'and t-x==2 and x==fs[-1][1]+12 and u16(b,x)==0x800b
        C['intervals']+=1
        lead=u16(b,t);tag=u16(b,t+2)
        p=t+4;r=counted(b,p,z);q=counted(b,r,z)if r is not None else None
        if lead!=1 or not 0x8000<=tag<0xffff or r is None or q is None or q+12!=z:
            refused.append([h,i,c,a,z,t,'leadOrFrameGuard']);continue
        C['checkedLaterFrames']+=1;C['frameBytes']+=q-p;C['shortLeadBytes']+=4;by[c]+=1
        for x0,y0 in ((p,r),(r,q)):
            for dx in(-4,-2,2,4):
                C['stringShiftTests']+=1;shift['string'+str(dx)]+=counted(b,x0+dx,z)==y0
        for dx in(-4,-2,2,4):
            C['leadShiftTests']+=1
            shift['lead'+str(dx)]+=u16(b,t+dx-2)==0x800b and u16(b,t+dx)==1 and 0x8000<=u16(b,t+dx+2)<0xffff and counted(b,p+dx,z)==r
        nz=[j for j,v in enumerate(b[q:z])if v];suffixNonzero.update(nz)
        rows.append([h,i,c,n,hs,a,z,t,t+4,[[p,r],[r,q]],k,nz])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,byCode=by,shifted=shift,suffixNonzero=suffixNonzero,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
