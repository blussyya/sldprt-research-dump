"""Check Original-derived middle journal zero runs against independent Net widths."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    d=json.loads(''.join(raw));P=base64.b64decode(d['proof']);runs=d.get('runs',{})
else:
    P=(S/f'EXP2596/{mode}.json.xz').read_bytes()
    runs=json.loads(lzma.decompress((Path(__file__).parent/'original.json.xz').read_bytes()))['derived']if mode=='net'else {}
assert sha256(P).hexdigest()=={'original':'3ac394014d4ad47746a875e2aa9c6d13be9980a760c86a9ca1a348fd13622c8a','net':'41101ecb7a66632ea0cde266e2284e45058fd1824d0be32038ce5a65f8eb3129'}[mode]
D=json.loads(lzma.decompress(P));W={r[0]:r[1:]for r in D['rows']}
assert len(W)==(205 if mode=='original'else 939)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Definition)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Definition$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
J=struct.pack('<3H',65535,0,11)+b'uoJournal_c'
pat=bytes(2)+(bytes.fromhex('fffeff00')+bytes(2))*3
C=collections.Counter();by=collections.Counter();zero=collections.defaultdict(collections.Counter);passes=collections.Counter();rows=[];fail=[]
def bands(positions):
    runs=[]
    for p in sorted(positions):
        if runs and p==runs[-1][1]:runs[-1][1]=p+1
        else:runs.append([p,p+1])
    return [q for q in runs if q[1]-q[0]>=4]
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('Definition'));b=base64.b64decode(v)
    cc,ii,a,z,hs,w,old=W.pop(h);assert (cc,ii,z,hs)==(c,i,len(b),sha256(b).hexdigest())and z-a==w
    assert b.count(J)==1 and string(b,b.index(J)+len(J))[0]==a and b[a+45:a+65]==pat
    C['rows']+=1;by[w]+=1;C['middleBytes']+=w-97
    C['tripleShiftTests']+=4;C['tripleShiftMatches']+=sum(b[a+45+dx:a+65+dx]==pat for dx in(-4,-2,2,4))
    assert a+65<=z-32
    if mode=='original':
        for q in range(65,w-32):zero[w][q]+=b[a+q]==0
    else:
        for l,r in runs.get(str(w),[]):
            assert 65<=l<r<=w-32 and r-l>=4
            ok=b[a+l:a+r]==bytes(r-l)
            C['runTests']+=1;C['runMatches']+=ok;passes[w,l,r]+=ok
            if not ok:fail.append([h,i,c,a,z,l,r])
    rows.append([h,i,c,len(b),hs,a,z,w])
assert proc.wait()==0 and not W
derived={str(w):bands(q for q in range(65,w-32)if zero[w][q]==n)for w,n in sorted(by.items())}if mode=='original'else {}
print(json.dumps(dict(counts=C,byWidth=by,derived=derived,runPasses=[[w,l,r,n,by[w]]for(w,l,r),n in sorted(passes.items())],rows=sorted(rows),refused=sorted(fail)),sort_keys=True,separators=(',',':')))
