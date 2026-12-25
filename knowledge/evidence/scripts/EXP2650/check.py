"""Check complete counted document path/name pairs within bounded CMgr metadata gaps."""
import sys,json,lzma,base64,subprocess,collections,re
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
scope=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(Path(__file__).parent/'windows.json.xz').read_bytes()
assert sha256(scope).hexdigest()=='6a3eccfd0edde1ac9101dc8b6caf529073766b66c910a9cb85791c86c596a928'
R=json.loads(lzma.decompress(scope));assert len(R)==188 and sum(r[4]-r[3]for r in R)==41586
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n in R:W[h].append([i,c,a,z,n])
atlas=lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes());assert sha256(atlas).hexdigest()=='a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c'
original=set(json.loads(atlas))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),mode],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];shift=collections.Counter();by=collections.Counter()
def decl(s):return bytes.fromhex('ffff0100')+len(s).to_bytes(2,'little')+s.encode('ascii')
EXT=decl('moExtObject_c');HANDLE=decl('moCStringHandle_c')
CS=bytes.fromhex('fffeff')
def extent(b,a,z):
    if not(0<=a<a+4<=z<=len(b))or b[a:a+3]!=CS or b[a+3]==255:return None
    e=a+4+2*b[a+3]
    return e if e<=z else None
def high(b,a):return a>=0 and a+2<=len(b)and 0x8000<=int.from_bytes(b[a:a+2],'little')<0xffff
def basename(t):return t.replace('\\','/').rsplit('/',1)[-1].casefold().removesuffix('.sldprt')
TR=(bytes.fromhex('020000'),bytes.fromhex('030000'),bytes.fromhex('050000'),bytes.fromhex('030001'))
for line in proc.stdout:
    h,c,rr,H=json.loads(line)
    if mode=='net'and h in original:continue
    i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v);n=len(b);hs=sha256(b).hexdigest()
    windows=W.pop(h)if mode=='original'else[[i,c,0,n,n]]
    ext=b.find(EXT);handle=b.find(HANDLE)
    C['streams']+=1
    for ii,cc,a,z,nn in windows:
        assert(i,c,n)==(ii,cc,nn)
        C['windows']+=1
        if ext<0 or handle<0:continue
        C['windowsWithEarlierLiteralPool']+=1
        hits=[]
        for m in re.finditer(CS,b[a:z]):
            x=a+m.start();s=x-2
            if s<max(a,ext+len(EXT),handle+len(HANDLE))or not high(b,s):continue
            y=extent(b,x,z)
            if y is None or y+2>z or b[y:y+2]!=b[s:x]:continue
            lo=y+2;hi=extent(b,lo,z)
            if hi is None or hi+3>z or b[hi:hi+3]not in TR:continue
            try:e,p=string(b,x);f,t=string(b,lo)
            except (AssertionError,IndexError,UnicodeError):continue
            if (e,f)!=(y,hi)or not p or not t or not p.casefold().endswith('.sldprt')or basename(t)!=basename(p):continue
            C['paired']+=1;C['pairedBytes']+=hi+3-s
            C['pathHasDirectory']+=('/'in p or '\\'in p);C['nameExactStem']+=p.replace('\\','/').rsplit('/',1)[-1].removesuffix('.sldprt')==t
            C['trailer'+b[hi:hi+3].hex()]+=1
            for dx in(-4,-2,2,4):
                C['shiftTests']+=1;shift[dx]+=b[s+dx:hi+3+dx]==b[s:hi+3]
            hits.append([s,x,y,lo,hi,hi+3,b[hi:hi+3].hex()])
        assert all(r[5]<=q[0]for r,q in zip(hits,hits[1:]))
        if hits:
            C['positiveWindows']+=1;by[c]+=len(hits);rows.append([h,i,c,n,hs,a,z,ext,handle,hits])
assert proc.wait()==0 and(mode=='net'or not W)
print(json.dumps(dict(counts=C,bySaveCode=by,shifted=shift,rows=sorted(rows),refused=refused),sort_keys=True,separators=(',',':')))
