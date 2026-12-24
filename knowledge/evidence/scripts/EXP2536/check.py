"""Check opaque counted-string frames between two checked property-name slots."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','ordinals'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','75904fab6fabe39bd6cb588f1471a33054410cec3fc8757a9668537229843ce3'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','77c27e45bb659c766341d4e97d7b76f7d0ddc6a9e0a00d0b4f659700dd226062')
}[p.mode]
if p.names=='-' and p.ordinals=='-':
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in(p.names,p.ordinals)]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,ordinalProof=[json.loads(lzma.decompress(x))for x in raw]
namesBy={r[0]:r for r in nameProof['rows']}
W={r[0]:r for r in ordinalProof['rows']}
assert len(W)==(28 if p.mode=='original' else 45)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
M=literal('moCusPropMassPropEle_c')
T=literal('moCusPropStringElem_c')
prefix=bytes.fromhex('fffeff')
def shape(b,a,lo,hi):
    if a<lo or a+4>hi or b[a:a+3]!=prefix or b[a+3]==255:return None
    end=a+4+2*b[a+3]
    return (a,end) if end<=hi else None
C=Counter();bridge=Counter();by=Counter();shift=Counter();mapped=Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(x for x in raw if x[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,listAt,begin,bound,n,starts,ordinalSpans=W.pop(h)
    _,ii0,cc0,length0,hsh0,oldSpans,nameRows=namesBy[h]
    assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)==(ii0,cc0,length0,hsh0)
    assert len(starts)==n and n>=2
    C['matchingStreams']+=1
    ends=dict(nameRows)
    candidates=[];pairs=set()
    for a,nextA in zip(starts,starts[1:]):
        lo=ends[a];hi=nextA-8
        assert lo<=hi
        C['intervals']+=1
        if b.find(M,lo,hi)>=0:
            C['massClassSkipped']+=1
            continue
        C['framingScanned']+=1
        found=[r for p0 in range(lo,hi-3) if (r:=shape(b,p0,lo,hi))]
        if len(found)!=3:
            refused.append([h,i,c,lo,hi,len(found),'shapeCount'])
            continue
        (a0,z0),(a1,z1),(a2,z2)=found
        if not(a0==lo+4 and a1==z0 and a2>=z1 and z2==hi and b[lo:lo+4]==bytes(4)):
            refused.append([h,i,c,lo,hi,len(found),'chain'])
            continue
        w=a2-z1
        if w==43 and b[z1+16:a2]==T:
            kind='literalBridge'
        elif w==18:
            t0,t1=struct.unpack_from('<H',b,z1+12)[0],struct.unpack_from('<H',b,z1+16)[0]
            if not(0x8000<=t0<0xffff and 0x8000<=t1<0xffff and t0!=t1 and b.find(T,0,z1)>=0):
                refused.append([h,i,c,lo,hi,len(found),'shortBridge'])
                continue
            pairs.add((t0,t1));kind='shortBridge'
        else:
            refused.append([h,i,c,lo,hi,len(found),'bridge'])
            continue
        candidates.append((lo,hi,kind,found))
    if len(pairs)>1:
        C['multipleShortPairsRefused']+=1
        for lo,hi,kind,r in candidates:
            refused.append([h,i,c,lo,hi,len(r),'shortPairDisagreement'])
        continue
    for lo,hi,kind,found in candidates:
        C['checkedIntervals']+=1;bridge[kind]+=1;by[c]+=1
        spans=[]
        for a,z in found:
            C['countedFrames']+=1
            C['emptyFrames']+=z-a==4
            mapped['cusProps.boundedOpaqueUnicodeCString']+=z-a
            # Check framing only. The string payload is neither decoded nor retained.
            for d in(-4,-2,2,4):
                r=shape(b,a+d,lo,hi)
                shift[str(d)]+=r is not None and r[1]==z
            assert not any(a<v and u<z for u,v,k in oldSpans+ordinalSpans)
            spans.append([a,z,'cusProps.boundedOpaqueUnicodeCString'])
        rows.append([h,i,c,length,hsh,lo,hi,kind,spans])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,bridgeKinds=bridge,bySaveCode=by,mapped=mapped,shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
