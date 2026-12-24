"""Assign local CusProps class aliases in checked property-list bridges."""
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
bridges=defaultdict(list)
for h,i,c,n,sha,lo,hi,k,fields in stringProof['rows']:
    bridges[h,i].append((lo,hi,k,fields))
assert len(W)==(28 if p.mode=='original'else 45)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
classes=('moCusPropMgr_c','moCusPropContainer_c','moFilePropContainer_c','suObList','moAdvCusPropList_c','moAdvCusProp_c')
T=literal('moCusPropStringElem_c')
C=Counter();by=Counter();shift=Counter();mapped=Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(x for x in raw if x[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,listAt,begin,bound,n,starts,ordSpans=W.pop(h)
    _,ii0,cc0,length0,hsh0,nameSpans,nameRows=namesBy[h]
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)==(ii0,cc0,length0,hsh0)
    C['matchingStreams']+=1
    sequence=[]
    for k in classes:
        pat=literal(k);a=b.find(pat)
        assert a>=0
        sequence.append([a,a+len(pat),k])
    (r0,r1,_),(c0,c1,_),(f0,f1,_),(s0,s1,_),(l0,l1,_),(p0,p1,_)=sequence
    x,y,z,f=struct.unpack_from('<4I',b,r1)
    guard=(r0==0 and r1+16==c0 and c1==f0 and s0-f1 in(0,2) and
           b[f1:s0]==bytes(s0-f1)and s1+2==l0 and b[s1:l0]==b'\x01\x00'
           and l1+2==p0 and u16(b,l1)==n and (x<0x8000 or x==0xffffffff)and y==1 and 0<z<0x8000 and f==0)
    if not guard:
        refused.append([h,i,c,'rootSequence'])
        continue
    assert all(any(u==a and v==z and k0=='cusProps.literalClassDeclaration'for u,v,k0 in nameSpans)for a,z,k in sequence)
    C['rootSequence']+=1
    # EXP-1032: each literal allocates a class and an object slot.
    # No other object frame precedes the sixth declaration in this checked prefix.
    advSlot=1+2*5
    immediate=(b[p1:p1+2]==b'\x01\x00'and b[p1+2:p1+2+len(T)]==T)
    if immediate:
        assert any(a==p1+2 and z==p1+2+len(T) and k=='cusProps.literalClassDeclaration'for a,z,k in nameSpans)
        C['immediateChildArchives']+=1
    for lo,hi,kind,spans in bridges[h,i]:
        C['bridges']+=1
        q=spans[1][1]
        assert spans[2][0]-q==(43 if kind=='literalBridge'else 18)
        a=q+12
        if u16(b,a)!=0x8000+advSlot or u16(b,a+2)!=1:
            refused.append([h,i,c,a,'advancedClassAlias'])
            continue
        C['advancedTag']+=1
        C['advancedTagLiteralBridge'if kind=='literalBridge'else 'advancedTagShortBridge']+=1
        for d in(-4,-2,2,4):
            shift['advanced'+str(d)]+=u16(b,a+d)==0x8000+advSlot
        fields=[[a,a+2,'cusProps.advancedPropertyLocalClassTagLE16']]
        if kind=='shortBridge':
            if immediate:
                childSlot=advSlot+2
                if u16(b,q+16)!=0x8000+childSlot:
                    refused.append([h,i,c,q+16,'stringElementAlias'])
                    continue
                C['immediateChildTag']+=1
                for d in(-4,-2,2,4):
                    shift['stringElement'+str(d)]+=u16(b,q+16+d)==0x8000+childSlot
                fields.append([q+16,q+18,'cusProps.stringElementLocalClassTagLE16'])
            else:C['unassignedChildTag']+=1
        allOld=nameSpans+ordSpans+[v for _,_,k,fs in bridges[h,i]for v in fs]
        assert all(not(u<b and a<v)for a,b,k in fields for u,v,k0 in allOld)
        for a,b0,k in fields:mapped[k]+=b0-a
        by[c]+=1
        rows.append([h,i,c,length,hsh,lo,hi,q,kind,sequence,immediate,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,bySaveCode=by,mapped=mapped,shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
