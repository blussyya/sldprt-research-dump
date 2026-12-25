"""Bound only counted Unicode metadata frames between independently witnessed names."""
from collections import Counter,defaultdict
from hashlib import sha256
import argparse,base64,json,lzma,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','windows'):P.add_argument(k)
p=P.parse_args()
if p.names==p.windows=='-':
    data=json.load(sys.stdin)
    raw=base64.b64decode(data['names']);windows=data['windows']
else:
    raw=Path(p.names).read_bytes()
    windows=json.loads(Path(p.windows).read_bytes())if p.mode=='original'else[]
pins={'original':'fa3128cc5879b5544e697136e6944de59b85dbd072fa72c18d2b39af200ba09d','net':'baf560949f482325782866c9acc486ab256a0f1b2199c7263c973c87bad6c4a3'}
assert sha256(raw).hexdigest()==pins[p.mode]
names=json.loads(lzma.decompress(raw))
W={r[0]:r for r in names['rows']}
B=defaultdict(list)
for h,i,c,a,z,l,r,n,hs in windows:B[h].append((i,c,a,z,n,hs))
if p.mode=='original':W={h:W[h]for h in B}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
cs=bytes.fromhex('fffeff')
def frame(b,a,lo,hi):
    if a<lo or a+4>hi or b[a:a+3]!=cs or b[a+3]==255:return None
    z=a+4+2*b[a+3]
    return(a,z)if z<=hi else None
C=Counter();shapes=Counter();proof=[];by=Counter();shift=Counter();tail=Counter()
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(r for r in raw if r[1].endswith('CusProps'));b=base64.b64decode(v)
    _,ii,cc,length,hsh,fields=W.pop(h)
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    C['files']+=1
    pairs={(z+4,nextA-4)for (a,z,k),(nextA,_,_)in zip(fields,fields[1:])}
    want=[(a,z)for ii,cc,a,z,n,hs in B[h]]if p.mode=='original'else sorted(pairs)
    assert all(q in pairs for q in want)
    if p.mode=='original':assert all((i,c,length,hsh)==(ii,cc,n,hs)for ii,cc,a,z,n,hs in B[h])
    for lo,hi in want:
        assert b[lo-4:lo]==bytes(4)
        assert struct.unpack_from('<I',b,hi)[0]in(9,11,41,43,73)
        if hi<=lo:continue
        C['windows']+=1
        q=lo;sp=[]
        while(f:=frame(b,q,lo,hi)):
            sp.append(f);q=f[1]
        if len(sp)!=2 or hi-q<12:continue
        C['twoFramePrefix']+=1
        for a,z in sp:
            for d in(-4,-2,2,4):
                s=frame(b,a+d,lo,hi)
                shift[str(d)]+=s is not None and s[1]==z
        C['tailPrefixPattern']+=b[q:q+12]==bytes.fromhex('ffffffff0100000000000000')
        # Preserve the remaining extent without assigning it.
        shapes[(len(sp),hi-q)]+=1;C['prefixFrames']+=len(sp)
        by[c]+=1
        proof.append([h,i,c,length,hsh,lo,hi,sp,hi-q])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=pins[p.mode],counts=C,shapes=[[k[0],k[1],v]for k,v in sorted(shapes.items())],shifted=shift,byCode=by,rows=sorted(proof)),sort_keys=True,separators=(',',':')))
