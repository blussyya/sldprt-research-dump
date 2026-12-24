"""Frame the final opaque strings in a checked custom-property list."""
import argparse
import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','ordinals','strings'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','75904fab6fabe39bd6cb588f1471a33054410cec3fc8757a9668537229843ce3','12f90548791140dbcb862e0ec3feee78b0916581360cc85647ca94e6f7843777'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','77c27e45bb659c766341d4e97d7b76f7d0ddc6a9e0a00d0b4f659700dd226062','dc9e6acedd8ec64635deb2eb093597dd2d373250527e83128c380fb7c81560b0')
}[p.mode]
if (p.names,p.ordinals,p.strings)==('-','-','-'):
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in(p.names,p.ordinals,p.strings)]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,ordinalProof,stringProof=[json.loads(lzma.decompress(x))for x in raw]
namesBy={r[0]:r for r in nameProof['rows']}
W={r[0]:r for r in ordinalProof['rows']}
priorStrings=defaultdict(list)
for h,i,c,n,sha,lo,hi,k,fields in stringProof['rows']:
    priorStrings[h,i].append((lo,hi,k,fields))
assert len(W)==(28 if p.mode=='original' else 45)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
M=literal('moCusPropMassPropEle_c')
CUT=literal('moCutListPropContainer_c')
prefix=bytes.fromhex('fffeff')
def frame(b,a,lo,hi):
    if a<lo or a+4>hi or b[a:a+3]!=prefix or b[a+3]==255:return None
    end=a+4+2*b[a+3]
    return (a,end)if end<=hi else None
C=Counter();by=Counter();kindCounts=Counter();mapped=Counter();shift=Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(x for x in raw if x[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,listAt,begin,bound,n,starts,ordinalSpans=W.pop(h)
    _,ii0,cc0,length0,hsh0,oldSpans,nameRows=namesBy[h]
    assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)==(ii0,cc0,length0,hsh0)
    C['matchingStreams']+=1
    lo=dict(nameRows)[starts[-1]];hi=bound
    if b.find(M,lo,hi)>=0:
        refused.append([h,i,c,lo,hi,'excludedClass'])
        continue
    found=[r for p0 in range(lo,hi-3)if (r:=frame(b,p0,lo,hi))]
    if len(found)!=2:
        refused.append([h,i,c,lo,hi,'shapeCount',len(found)])
        continue
    (a0,z0),(a1,z1)=found
    w=hi-z1
    eof=hi==len(b)
    if not(a0==lo+4 and a1==z0 and b[lo:lo+4]==bytes(4)and ((eof and w==22)or(not eof and w==14 and b[hi:hi+len(CUT)]==CUT))):
        refused.append([h,i,c,lo,hi,'chain'])
        continue
    C['boundedTwoFrames']+=1
    sources=[f[1][1]for _,_,k,f in priorStrings[h,i]]
    matching=sorted(q for q in sources if b[q:q+12]==b[z1:z1+12])
    if not matching:
        refused.append([h,i,c,lo,hi,'priorBridge'])
        continue
    C['priorBridgePrefix']+=1
    if b[z1:hi]!=struct.pack('<IIIH',0xffffffff,1,0,0)+bytes(8 if eof else 0):
        refused.append([h,i,c,lo,hi,'terminalEnvelope'])
        continue
    C['accepted']+=1
    kind='eof'if eof else 'literalCutList'
    kindCounts[kind]+=1;by[c]+=1
    fields=[]
    for a,z in found:
        C['countedFrames']+=1
        C['emptyFrames']+=z-a==4
        mapped['cusProps.boundedFinalOpaqueUnicodeCString']+=z-a
        for d in(-4,-2,2,4):
            r=frame(b,a+d,lo,hi)
            shift[str(d)]+=r is not None and r[1]==z
        fields.append([a,z,'cusProps.boundedFinalOpaqueUnicodeCString'])
    fields.append([z1,hi,'cusProps.boundedTerminalEnvelopeUnknown'])
    mapped['cusProps.boundedTerminalEnvelopeUnknown']+=hi-z1
    allOld=oldSpans+ordinalSpans+[v for _,_,k,ff in priorStrings[h,i]for v in ff]
    assert all(not(a<v and u<z)for a,z,k in fields for u,v,old in allOld)
    rows.append([h,i,c,length,hsh,lo,hi,kind,matching[0],fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,kindCounts=kindCounts,bySaveCode=by,mapped=mapped,shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
